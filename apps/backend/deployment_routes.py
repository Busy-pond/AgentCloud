"""deployment_routes.py
-----------------------
FastAPI endpoints for Member 4 deployment orchestration:
- POST /deployments/orchestrate: Launch pipeline with full Member 4 guards
- GET /deployments/{id}/stream: Real-time Server-Sent Events (SSE) progress stream
- POST /deployments/{id}/cancel: Safe cancellation and cleanup
- POST /deployments/{id}/approve: Manual gate sign-off
- GET /deployments/{id}/status: Current OCC-protected state snapshot
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any, Optional

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from adapters.contracts import IssueSeverity
from adapters.service_adapters import RealAnalyzerAdapter, RealDockerTesterAdapter, RealAgentAdapter
from deployment_events import event_broker
from deployment_state import DeploymentState, DurableDeploymentStore
from orchestrator import PipelineOrchestrator, OrchestratorConfig
from config import settings

logger = logging.getLogger("agentcloud.backend.deployment_routes")

router = APIRouter(prefix="/deployments", tags=["Deployment Orchestration"])

# Shared durable deployment store
deployment_store = DurableDeploymentStore()


class OrchestrationRequest(BaseModel):
    repository: dict[str, Any]
    access_token: str
    target_revision: Optional[str] = None
    require_manual_approval: bool = False


class ApprovalRequest(BaseModel):
    approver: str = Field(..., description="User or system entity approving deployment")


class DeploymentStatusResponse(BaseModel):
    id: str
    state: str
    version: int
    initial_commit_sha: Optional[str] = None
    approved_artifact_hash: Optional[str] = None
    sandbox_id: Optional[str] = None
    error: Optional[str] = None
    remediation_attempts_count: int = 0
    events: list[dict[str, Any]] = []


async def _run_pipeline_background(deployment_id: str, access_token: str, require_manual_approval: bool) -> None:
    """Async background task executing the pipeline with progress broadcasts."""
    analyzer = RealAnalyzerAdapter(access_token=access_token)
    docker_tester_url = getattr(settings, "DOCKER_TESTER_URL", "http://localhost:8001")
    docker_service = RealDockerTesterAdapter(docker_tester_url=docker_tester_url)
    agent = RealAgentAdapter()

    orchestrator = PipelineOrchestrator(
        store=deployment_store,
        analyzer=analyzer,
        sandbox=docker_service,
        tester=docker_service,
        agent=agent,
        deployer=docker_service,
        config=OrchestratorConfig(require_manual_approval=require_manual_approval),
    )

    try:
        await event_broker.publish(deployment_id, "STATE_CHANGED", {"state": DeploymentState.SCANNING})
        result = await orchestrator.execute(deployment_id)
        await event_broker.publish(
            deployment_id,
            "COMPLETED",
            {
                "state": result.state,
                "artifact_hash": result.approved_artifact_hash,
                "error": result.error,
            },
        )
    except Exception as exc:
        logger.error("Pipeline background execution failed for %s: %s", deployment_id, exc)
        await event_broker.publish(
            deployment_id,
            "ERROR",
            {"state": DeploymentState.ERROR, "error": str(exc)},
        )


@router.post("/orchestrate", status_code=status.HTTP_202_ACCEPTED)
async def start_orchestration(
    request: OrchestrationRequest,
    background_tasks: BackgroundTasks,
) -> dict[str, Any]:
    """Launch the comprehensive Member 4 deployment orchestration pipeline."""
    record = deployment_store.create(
        repository=request.repository,
        initial_commit_sha=request.target_revision,
    )
    record.requires_manual_approval = request.require_manual_approval

    if getattr(settings, "USE_CELERY", False):
        try:
            from tasks import run_deployment_pipeline
            run_deployment_pipeline.delay(
                record.id,
                request.repository,
                request.access_token,
                request.target_revision,
                request.require_manual_approval,
            )
        except Exception as exc:
            logger.warning("Failed to dispatch to Celery worker, falling back to BackgroundTasks: %s", exc)
            background_tasks.add_task(
                _run_pipeline_background,
                record.id,
                request.access_token,
                request.require_manual_approval,
            )
    else:
        background_tasks.add_task(
            _run_pipeline_background,
            record.id,
            request.access_token,
            request.require_manual_approval,
        )

    return {
        "deployment_id": record.id,
        "state": record.state,
        "version": record.version,
        "stream_url": f"/deployments/{record.id}/stream",
    }


@router.get("/{deployment_id}/status", response_model=DeploymentStatusResponse)
async def get_deployment_status(deployment_id: str) -> DeploymentStatusResponse:
    """Retrieve full OCC-guarded state and history for a deployment."""
    record = deployment_store.get(deployment_id)
    if not record:
        raise HTTPException(status_code=404, detail=f"Deployment {deployment_id} not found")

    return DeploymentStatusResponse(
        id=record.id,
        state=record.state,
        version=record.version,
        initial_commit_sha=record.initial_commit_sha,
        approved_artifact_hash=record.approved_artifact_hash,
        sandbox_id=record.sandbox_id,
        error=record.error,
        remediation_attempts_count=len(record.remediation_history),
        events=record.events,
    )


@router.post("/{deployment_id}/cancel")
async def cancel_deployment(deployment_id: str) -> dict[str, Any]:
    """Safely cancel an active deployment and trigger resource cleanup."""
    record = deployment_store.get(deployment_id)
    if not record:
        raise HTTPException(status_code=404, detail="Deployment not found")

    analyzer = RealAnalyzerAdapter(access_token="")
    docker_service = RealDockerTesterAdapter(docker_tester_url=getattr(settings, "DOCKER_TESTER_URL", "http://localhost:8001"))
    agent = RealAgentAdapter()

    orchestrator = PipelineOrchestrator(
        store=deployment_store,
        analyzer=analyzer,
        sandbox=docker_service,
        tester=docker_service,
        agent=agent,
        deployer=docker_service,
    )

    cancelled = await orchestrator.cancel(deployment_id)
    await event_broker.publish(deployment_id, "CANCELLED", {"state": cancelled.state})

    return {"deployment_id": cancelled.id, "state": cancelled.state}


@router.post("/{deployment_id}/approve")
async def approve_deployment(deployment_id: str, body: ApprovalRequest) -> dict[str, Any]:
    """Approve a deployment held at the BLOCKED / GATED stage."""
    record = deployment_store.get(deployment_id)
    if not record:
        raise HTTPException(status_code=404, detail="Deployment not found")

    if record.state != DeploymentState.BLOCKED:
        raise HTTPException(
            status_code=400,
            detail=f"Deployment in state {record.state} cannot be manually approved",
        )

    record.approved_by = body.approver
    # Transition to DEPLOYING
    deployment_store.transition(
        deployment_id,
        DeploymentState.DEPLOYING,
        expected_version=record.version,
    )
    await event_broker.publish(deployment_id, "APPROVED", {"approved_by": body.approver})

    return {"deployment_id": record.id, "state": DeploymentState.DEPLOYING}


@router.get("/{deployment_id}/stream")
async def stream_deployment_progress(deployment_id: str) -> StreamingResponse:
    """Server-Sent Events (SSE) endpoint providing live progress updates to frontend clients."""
    record = deployment_store.get(deployment_id)
    if not record:
        raise HTTPException(status_code=404, detail="Deployment not found")

    async def event_generator():
        # Emit initial state snapshot
        initial_payload = {
            "deployment_id": record.id,
            "event": "SNAPSHOT",
            "data": {
                "state": record.state,
                "version": record.version,
                "remediation_history_count": len(record.remediation_history),
                "error": record.error,
            },
        }
        yield f"data: {json.dumps(initial_payload)}\n\n"

        async for event in event_broker.subscribe(deployment_id):
            yield f"data: {json.dumps(event)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
