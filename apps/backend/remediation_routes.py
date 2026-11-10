"""
remediation_routes.py
---------------------
FastAPI endpoints for the Phase 3 AI Remediation Agent.

Remediation now runs inside the deployment pipeline (REMEDIATING → AWAITING_APPROVAL) and its
results live in the ``remediation_jobs`` table. Routes are scoped by deployment and require a
session that owns the deployment; clients never pass raw sandbox IDs.

Routes
------
  POST  /remediate/{deployment_id}          Re-run the agent while the deployment awaits approval
  GET   /remediate/{deployment_id}/status   Status of the latest remediation job
  GET   /remediate/{deployment_id}/result   Full result (tool calls, diff, user actions)
  GET   /remediate/{deployment_id}/changes  Change manifest for the diff viewer
"""

from __future__ import annotations

import logging
import re
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from config import settings
from dependencies import get_orchestrator, get_remediation_store
from deployment import Deployment, DeploymentOrchestrator, DeploymentState, InvalidStateTransition
from pipeline_queue import PipelineQueue, get_pipeline_queue
from rate_limit import rate_limited
from session_auth import get_owned_deployment

logger = logging.getLogger("agentcloud.backend.remediation_routes")

router = APIRouter(prefix="/remediate", tags=["remediation"])


# ---------------------------------------------------------------------------
# Response schemas
# ---------------------------------------------------------------------------

class RemediationJobStatus(BaseModel):
    deployment_id: str
    status: str                       # RemediationStatus value
    attempt: int = 1
    issues_resolved: list[str] = []
    issues_skipped: list[str] = []
    files_changed: list[str] = []
    tool_calls_count: int = 0
    error: str | None = None
    result_available: bool = False


def _latest_job(deployment: Deployment, jobs):
    job = jobs.latest(deployment.id)
    if job is None:
        if deployment.state == DeploymentState.REMEDIATING:
            return None
        raise HTTPException(status_code=404, detail="No remediation job found for this deployment.")
    return job


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post(
    "/{deployment_id}",
    response_model=RemediationJobStatus,
    status_code=202,
    dependencies=[Depends(rate_limited("remediate", lambda: settings.RATE_LIMIT_REMEDIATIONS_PER_HOUR))],
)
async def rerun_remediation(
    deployment: Deployment = Depends(get_owned_deployment),
    orchestrator: DeploymentOrchestrator = Depends(get_orchestrator),
    queue: PipelineQueue = Depends(get_pipeline_queue),
) -> RemediationJobStatus:
    """Discard the pending proposal and let the agent try again (only while awaiting approval)."""
    try:
        orchestrator.request_remediation_rerun(deployment.id)
    except InvalidStateTransition as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    queue.enqueue_run(deployment.id)
    return RemediationJobStatus(deployment_id=deployment.id, status="pending")


@router.get("/{deployment_id}/status", response_model=RemediationJobStatus)
async def get_remediation_status(
    deployment: Deployment = Depends(get_owned_deployment),
    jobs=Depends(get_remediation_store),
) -> RemediationJobStatus:
    """Returns pending/running while the agent works, then completed, failed or blocked_by_user."""
    try:
        job = _latest_job(deployment, jobs)
    except HTTPException:
        job = None

    if job is None:
        is_active = deployment.state == DeploymentState.REMEDIATING
        return RemediationJobStatus(
            deployment_id=deployment.id,
            status="running" if is_active else "completed",
            attempt=1,
            result_available=False,
        )

    result: dict[str, Any] = job.result or {}
    return RemediationJobStatus(
        deployment_id=deployment.id,
        status=job.status,
        attempt=result.get("attempt", 1),
        issues_resolved=result.get("issues_resolved", []),
        issues_skipped=result.get("issues_skipped", []),
        files_changed=result.get("files_changed", []),
        tool_calls_count=len(result.get("tool_calls", [])),
        error=job.error or result.get("error"),
        result_available=bool(job.result),
    )


@router.get("/{deployment_id}/result")
async def get_remediation_result(
    deployment: Deployment = Depends(get_owned_deployment),
    jobs=Depends(get_remediation_store),
) -> dict[str, Any]:
    """Full RemediationResult: tool-call audit log, git diff, user actions, post-analysis."""
    try:
        job = _latest_job(deployment, jobs)
    except HTTPException:
        job = None

    if job is None or not job.result:
        return {
            "deployment_id": deployment.id,
            "status": "completed",
            "attempt": 1,
            "tool_calls": [],
            "git_diff": "",
            "files_changed": [],
            "issues_resolved": [],
            "issues_skipped": [],
            "user_actions": [],
        }
    return job.result


@router.get("/{deployment_id}/changes")
async def get_sandbox_changes(
    deployment: Deployment = Depends(get_owned_deployment),
    jobs=Depends(get_remediation_store),
) -> dict[str, Any]:
    """
    Phase 4 handoff endpoint: the git diff and changed file list for the diff inspector UI.
    """
    try:
        job = _latest_job(deployment, jobs)
    except HTTPException:
        job = None

    if job is None or not job.result:
        return {
            "deployment_id": deployment.id,
            "state": deployment.state,
            "summary": {
                "files_added": 0,
                "files_modified": 0,
                "files_deleted": 0,
                "total_insertions": 0,
                "total_deletions": 0,
            },
            "changes": [],
        }
    result = job.result
    git_diff: str = result.get("git_diff", "") or ""

    changes = []
    for file_path in result.get("files_changed", []):
        if file_path.startswith("[DELETED] "):
            actual_path = file_path[len("[DELETED] "):]
            file_diff = _extract_file_diff(actual_path, git_diff) or f"--- {actual_path}\n+++ /dev/null\n"
            change_type = "deleted"
        else:
            actual_path = file_path
            file_diff = _extract_file_diff(file_path, git_diff)
            change_type = "added" if "new file mode" in file_diff else "modified"
        insertions, deletions = _count(file_diff)
        changes.append({
            "file_path": actual_path,
            "change_type": change_type,
            "insertions": insertions,
            "deletions": deletions,
            "diff": file_diff,
        })

    total_insertions, total_deletions = _count(git_diff)

    return {
        "deployment_id": deployment.id,
        "state": deployment.state,
        "summary": {
            "files_added": len([c for c in changes if c["change_type"] == "added"]),
            "files_modified": len([c for c in changes if c["change_type"] == "modified"]),
            "files_deleted": len([c for c in changes if c["change_type"] == "deleted"]),
            "total_insertions": total_insertions,
            "total_deletions": total_deletions,
        },
        "changes": changes,
        "full_diff": git_diff,
        "user_actions": result.get("user_actions", []),
    }


def _count(diff: str) -> tuple[int, int]:
    lines = diff.splitlines()
    return (
        sum(line.startswith("+") and not line.startswith("+++") for line in lines),
        sum(line.startswith("-") and not line.startswith("---") for line in lines),
    )


def _extract_file_diff(file_path: str, full_diff: str) -> str:
    """Extract the diff section for a specific file from the full git diff output."""
    header = re.compile(rf"^diff --git a/{re.escape(file_path)} b/")
    lines = full_diff.splitlines(keepends=True)
    capturing = False
    file_diff_lines = []

    for line in lines:
        if line.startswith("diff --git"):
            if capturing:
                break  # Next file started
            capturing = bool(header.match(line))
        elif line.startswith("--- git status ---"):
            break

        if capturing:
            file_diff_lines.append(line)

    return "".join(file_diff_lines)
