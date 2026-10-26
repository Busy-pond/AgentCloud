"""
remediation_routes.py
---------------------
FastAPI endpoints for the Phase 3 AI Remediation Agent.

Routes
------
  POST  /remediate/{sandbox_id}         Start a remediation job
  GET   /remediate/{sandbox_id}/status  Poll the status of a running job
  GET   /remediate/{sandbox_id}/result  Get the full result once complete

The remediation runs as a background task so the HTTP response is immediate.
Clients poll /status or use the SSE stream for live tool call updates.
"""

from __future__ import annotations

import asyncio
import json
import logging
import sys
from pathlib import Path
from typing import Any

from fastapi import APIRouter, BackgroundTasks, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

# Resolve the repo-scanner path so we can import the agent package
repo_scanner_path = Path(__file__).resolve().parents[2] / "services" / "repo-scanner"
if str(repo_scanner_path) not in sys.path:
    sys.path.insert(0, str(repo_scanner_path))

from agent.remediation_agent import RemediationOrchestrator
from agent.models import RemediationResult, RemediationStatus

logger = logging.getLogger("agentcloud.backend.remediation_routes")

router = APIRouter(prefix="/remediate", tags=["remediation"])

# In-memory store for active remediation jobs (replace with Redis in prod)
_remediation_jobs: dict[str, dict[str, Any]] = {}


# ---------------------------------------------------------------------------
# Request / response schemas
# ---------------------------------------------------------------------------

class RemediationRequest(BaseModel):
    """Payload to kick off a remediation job."""
    sandbox_id: str
    issues: list[dict[str, Any]]     # ReadinessIssue dicts from Phase 2
    analysis: dict[str, Any]          # Full DeploymentReadinessAnalysis.model_dump()


class RemediationJobStatus(BaseModel):
    sandbox_id: str
    status: str                       # RemediationStatus value
    attempt: int = 1
    issues_resolved: list[str] = []
    issues_skipped: list[str] = []
    files_changed: list[str] = []
    tool_calls_count: int = 0
    error: str | None = None
    result_available: bool = False


# ---------------------------------------------------------------------------
# Background remediation task
# ---------------------------------------------------------------------------

def _run_remediation_background(
    sandbox_id: str,
    issues: list[dict[str, Any]],
    analysis: dict[str, Any],
) -> None:
    """Blocking remediation runner executed in a thread pool by BackgroundTasks."""
    logger.info("Starting remediation background job for sandbox: %s", sandbox_id)

    _remediation_jobs[sandbox_id] = {
        "status": RemediationStatus.RUNNING,
        "result": None,
        "error": None,
    }

    try:
        orchestrator = RemediationOrchestrator(sandbox_id)
        result = orchestrator.remediate(issues, analysis)
        _remediation_jobs[sandbox_id]["result"] = result
        _remediation_jobs[sandbox_id]["status"] = result.status
        logger.info(
            "Remediation job completed for sandbox %s with status: %s",
            sandbox_id, result.status
        )
    except Exception as e:
        logger.exception("Remediation job failed for sandbox %s: %s", sandbox_id, e)
        _remediation_jobs[sandbox_id]["status"] = RemediationStatus.FAILED
        _remediation_jobs[sandbox_id]["error"] = str(e)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/{sandbox_id}", response_model=RemediationJobStatus)
async def start_remediation(
    sandbox_id: str,
    request: RemediationRequest,
    background_tasks: BackgroundTasks,
) -> RemediationJobStatus:
    """
    Kick off a remediation job for the given sandbox.

    The agent starts immediately in the background. Poll
    GET /remediate/{sandbox_id}/status for live progress.
    """
    if sandbox_id in _remediation_jobs:
        existing = _remediation_jobs[sandbox_id]
        if existing["status"] == RemediationStatus.RUNNING:
            raise HTTPException(
                status_code=409,
                detail=f"A remediation job is already running for sandbox '{sandbox_id}'."
            )

    # Validate that there are actually issues to process
    if not request.issues:
        raise HTTPException(
            status_code=400,
            detail="No issues provided. Run the analyzer first (Phase 2)."
        )

    # Register as pending before starting
    _remediation_jobs[sandbox_id] = {
        "status": RemediationStatus.PENDING,
        "result": None,
        "error": None,
    }

    background_tasks.add_task(
        _run_remediation_background,
        sandbox_id,
        request.issues,
        request.analysis,
    )

    logger.info("Queued remediation job for sandbox: %s", sandbox_id)

    return RemediationJobStatus(
        sandbox_id=sandbox_id,
        status=RemediationStatus.PENDING,
    )


@router.get("/{sandbox_id}/status", response_model=RemediationJobStatus)
async def get_remediation_status(sandbox_id: str) -> RemediationJobStatus:
    """
    Poll the current status of a remediation job.

    Returns PENDING, RUNNING, COMPLETED, FAILED, or BLOCKED_BY_USER.
    Once COMPLETED, fetch the full result from GET /remediate/{sandbox_id}/result.
    """
    job = _remediation_jobs.get(sandbox_id)
    if not job:
        raise HTTPException(
            status_code=404,
            detail=f"No remediation job found for sandbox '{sandbox_id}'."
        )

    result: RemediationResult | None = job.get("result")

    return RemediationJobStatus(
        sandbox_id=sandbox_id,
        status=str(job["status"]),
        attempt=result.attempt if result else 1,
        issues_resolved=result.issues_resolved if result else [],
        issues_skipped=result.issues_skipped if result else [],
        files_changed=result.files_changed if result else [],
        tool_calls_count=len(result.tool_calls) if result else 0,
        error=job.get("error") or (result.error if result else None),
        result_available=result is not None,
    )


@router.get("/{sandbox_id}/result")
async def get_remediation_result(sandbox_id: str) -> dict[str, Any]:
    """
    Get the full RemediationResult once the job has completed.

    Includes:
    - All tool call audit logs
    - Git diff of all sandbox changes
    - User action requests for agent_allowed=False issues
    - Post-analysis readiness report
    """
    job = _remediation_jobs.get(sandbox_id)
    if not job:
        raise HTTPException(
            status_code=404,
            detail=f"No remediation job found for sandbox '{sandbox_id}'."
        )

    if job["status"] == RemediationStatus.RUNNING:
        raise HTTPException(
            status_code=202,
            detail="Remediation is still running. Poll /status for updates."
        )

    result: RemediationResult | None = job.get("result")
    if not result:
        raise HTTPException(
            status_code=500,
            detail=job.get("error", "Remediation failed with no result.")
        )

    return result.model_dump()


@router.get("/{sandbox_id}/changes")
async def get_sandbox_changes(sandbox_id: str) -> dict[str, Any]:
    """
    Phase 4 handoff endpoint: returns the git diff and changed file list
    for the Antigravity-style diff inspector UI.

    Returns the structured change manifest needed by the Phase 4 diff viewer.
    """
    job = _remediation_jobs.get(sandbox_id)
    if not job:
        raise HTTPException(
            status_code=404,
            detail=f"No remediation job found for sandbox '{sandbox_id}'."
        )

    result: RemediationResult | None = job.get("result")
    if not result:
        raise HTTPException(
            status_code=404,
            detail="No result available yet."
        )

    # Build the Phase 4 change manifest structure
    changes = []
    for file_path in result.files_changed:
        if file_path.startswith("[DELETED] "):
            actual_path = file_path[len("[DELETED] "):]
            changes.append({
                "file_path": actual_path,
                "change_type": "deleted",
                "insertions": 0,
                "deletions": 0,
                "diff": f"--- {actual_path}\n+++ /dev/null\n",
            })
        else:
            changes.append({
                "file_path": file_path,
                "change_type": "added",   # Will be refined by parsing the diff
                "insertions": 0,
                "deletions": 0,
                "diff": _extract_file_diff(file_path, result.git_diff),
            })

    # Parse diff stats
    total_insertions = sum(
        line.startswith("+") and not line.startswith("+++")
        for line in result.git_diff.splitlines()
    )
    total_deletions = sum(
        line.startswith("-") and not line.startswith("---")
        for line in result.git_diff.splitlines()
    )

    return {
        "sandbox_id": sandbox_id,
        "summary": {
            "files_added": len([c for c in changes if c["change_type"] == "added"]),
            "files_modified": len([c for c in changes if c["change_type"] == "modified"]),
            "files_deleted": len([c for c in changes if c["change_type"] == "deleted"]),
            "total_insertions": total_insertions,
            "total_deletions": total_deletions,
        },
        "changes": changes,
        "full_diff": result.git_diff,
        "user_actions": [ua.model_dump() for ua in result.user_actions],
    }


def _extract_file_diff(file_path: str, full_diff: str) -> str:
    """Extract the diff section for a specific file from the full git diff output."""
    lines = full_diff.splitlines(keepends=True)
    capturing = False
    file_diff_lines = []

    for line in lines:
        if line.startswith("diff --git") and file_path in line:
            capturing = True
        elif line.startswith("diff --git") and capturing:
            break  # Next file started

        if capturing:
            file_diff_lines.append(line)

    return "".join(file_diff_lines)
