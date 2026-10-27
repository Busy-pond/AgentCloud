"""Read-only sandbox observability, proxied to docker-tester and keyed by deployment.

The backend holds no SandboxManager and no Docker client. Callers address a deployment they
own; the backend resolves its current workspace sandbox and forwards the request.
"""

from __future__ import annotations

import asyncio
import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse

from dependencies import get_docker_tester
from deployment import Deployment
from docker_tester_client import DockerTesterClient, DockerTesterError
from session_auth import get_owned_deployment

logger = logging.getLogger("agentcloud.backend.sandbox_routes")

router = APIRouter(prefix="/sandboxes", tags=["sandboxes"])


def _sandbox_id(deployment: Deployment) -> str:
    if not deployment.sandbox_id:
        raise HTTPException(status_code=404, detail="This deployment has no active sandbox")
    return deployment.sandbox_id


async def _proxy(client: DockerTesterClient, deployment: Deployment, suffix: str = "", params: dict | None = None):
    try:
        return await asyncio.to_thread(client.sandbox_get, _sandbox_id(deployment), suffix, params)
    except DockerTesterError as exc:
        if exc.status_code == 404:
            raise HTTPException(status_code=404, detail="Sandbox not found")
        logger.warning("sandbox proxy failed", extra={"deployment_id": deployment.id, "suffix": suffix})
        raise HTTPException(status_code=502, detail="Sandbox service unavailable")


@router.get("/{deployment_id}")
async def get_sandbox_snapshot(deployment: Deployment = Depends(get_owned_deployment), client: DockerTesterClient = Depends(get_docker_tester)):
    """Normalized real-time snapshot of the deployment's workspace sandbox."""
    return await _proxy(client, deployment)


@router.get("/{deployment_id}/metrics")
async def get_sandbox_metrics(
    deployment: Deployment = Depends(get_owned_deployment),
    client: DockerTesterClient = Depends(get_docker_tester),
    history: bool = Query(default=False),
    limit: int = Query(default=100, ge=1, le=1000),
):
    return await _proxy(client, deployment, "/metrics", {"history": history, "limit": limit})


@router.get("/{deployment_id}/processes")
async def get_sandbox_processes(deployment: Deployment = Depends(get_owned_deployment), client: DockerTesterClient = Depends(get_docker_tester)):
    return await _proxy(client, deployment, "/processes")


@router.get("/{deployment_id}/logs")
async def get_sandbox_logs(
    deployment: Deployment = Depends(get_owned_deployment),
    client: DockerTesterClient = Depends(get_docker_tester),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    service: str | None = Query(default=None),
    level: str | None = Query(default=None),
):
    params = {"limit": limit, "offset": offset}
    if service:
        params["service"] = service
    if level:
        params["level"] = level
    return await _proxy(client, deployment, "/logs", params)


@router.get("/{deployment_id}/timeline")
async def get_sandbox_timeline(deployment: Deployment = Depends(get_owned_deployment), client: DockerTesterClient = Depends(get_docker_tester)):
    return await _proxy(client, deployment, "/timeline")


@router.get("/{deployment_id}/security")
async def get_sandbox_security(deployment: Deployment = Depends(get_owned_deployment), client: DockerTesterClient = Depends(get_docker_tester)):
    return await _proxy(client, deployment, "/security")


@router.get("/{deployment_id}/events")
async def stream_sandbox_events(
    deployment: Deployment = Depends(get_owned_deployment),
    client: DockerTesterClient = Depends(get_docker_tester),
    max_seconds: float = Query(default=600, gt=0, le=3600),
):
    """Relays the docker-tester SSE stream for this deployment's sandbox."""
    sandbox_id = _sandbox_id(deployment)

    def relay():
        try:
            for line in client.stream(f"/sandboxes/{sandbox_id}/events", {"max_seconds": max_seconds}):
                yield f"{line}\n"
        except DockerTesterError:
            yield "event: error\ndata: sandbox stream unavailable\n\n"

    return StreamingResponse(
        relay(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"},
    )
