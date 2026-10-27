"""Deployment lifecycle API. Every route requires a bearer session and ownership of the deployment."""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse, StreamingResponse
from pydantic import BaseModel, Field

from config import settings
from dependencies import get_deployment_store, get_docker_tester, get_orchestrator, get_secret_store
from deployment import (
    IN_FLIGHT_STATES,
    Deployment,
    DeploymentOrchestrator,
    DeploymentState,
    InvalidStateTransition,
    missing_secret_keys,
)
from docker_tester_client import DockerTesterClient, DockerTesterError
from github_auth import GitHubError, format_repository, get_installation_repository, open_pull_request
from pipeline_queue import PipelineQueue, get_pipeline_queue
from rate_limit import rate_limited
from session_auth import get_current_session, get_owned_deployment
from stores import SecretsUnavailableError, SessionRecord

logger = logging.getLogger("agentcloud.backend.deployment_routes")

router = APIRouter(prefix="/deployments", tags=["deployments"])


class DeploymentRequest(BaseModel):
    repository_id: int


class SecretsRequest(BaseModel):
    values: dict[str, str] = Field(default_factory=dict, repr=False)


def summarize(d: Deployment) -> dict[str, Any]:
    return {
        "id": d.id,
        "repository": {"full_name": d.repository.get("full_name"), "id": d.repository.get("id")},
        "slug": d.slug,
        "state": d.state,
        "url": d.url,
        "error": d.error,
        "created_at": d.created_at,
        "updated_at": d.updated_at,
    }


def _conflict(exc: InvalidStateTransition) -> HTTPException:
    return HTTPException(status_code=409, detail=str(exc))


@router.post("", status_code=202, dependencies=[Depends(rate_limited("deployments", lambda: settings.RATE_LIMIT_DEPLOYMENTS_PER_HOUR))])
async def create_deployment(
    request: DeploymentRequest,
    session: SessionRecord = Depends(get_current_session),
    store=Depends(get_deployment_store),
    queue: PipelineQueue = Depends(get_pipeline_queue),
):
    mine = store.list_for_owner(session.owner_key)
    if sum(1 for d in mine if d.state in IN_FLIGHT_STATES) >= settings.MAX_ACTIVE_PIPELINES_PER_USER:
        raise HTTPException(status_code=429, detail="Too many deployments in progress; wait for one to finish")
    if len(mine) >= settings.MAX_APPS_PER_USER:
        raise HTTPException(status_code=429, detail="Deployment limit reached; delete an existing deployment first")

    try:
        repository = await get_installation_repository(session.installation_id, request.repository_id)
    except GitHubError:
        logger.exception("repository lookup failed")
        raise HTTPException(status_code=502, detail="Unable to reach GitHub")
    if not repository:
        raise HTTPException(status_code=404, detail="Repository not found in this installation")

    deployment = store.create(format_repository(repository), owner_key=session.owner_key, installation_id=session.installation_id)
    queue.enqueue_run(deployment.id)
    return deployment.to_dict()


@router.get("")
async def list_deployments(session: SessionRecord = Depends(get_current_session), store=Depends(get_deployment_store)):
    return {"deployments": [summarize(d) for d in store.list_for_owner(session.owner_key)]}


@router.get("/{deployment_id}")
async def get_deployment(deployment: Deployment = Depends(get_owned_deployment)):
    return deployment.to_dict()


@router.get("/{deployment_id}/events")
async def stream_deployment_events(
    deployment: Deployment = Depends(get_owned_deployment),
    store=Depends(get_deployment_store),
    max_seconds: float = Query(default=600, gt=0, le=3600),
):
    """SSE of state changes. Reads the database, so it works from any backend replica."""

    async def gen():
        last = None
        loop = asyncio.get_running_loop()
        stop_at = loop.time() + max_seconds
        while loop.time() < stop_at:
            current = store.get(deployment.id)
            if current is None:
                yield "event: deleted\ndata: {}\n\n"
                return
            marker = (current.state, current.updated_at)
            if marker != last:
                last = marker
                payload = {"state": current.state, "error": current.error, "url": current.url, "updated_at": current.updated_at}
                yield f"event: state\ndata: {json.dumps(payload, default=str)}\n\n"
            else:
                yield ": keepalive\n\n"
            await asyncio.sleep(2)

    return StreamingResponse(gen(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# -- approval gate ---------------------------------------------------------------

@router.post("/{deployment_id}/approve")
async def approve_deployment(
    deployment: Deployment = Depends(get_owned_deployment),
    orchestrator: DeploymentOrchestrator = Depends(get_orchestrator),
    queue: PipelineQueue = Depends(get_pipeline_queue),
):
    try:
        updated = orchestrator.approve(deployment.id)
    except InvalidStateTransition as exc:
        raise _conflict(exc)
    queue.enqueue_run(deployment.id)
    return updated.to_dict()


@router.post("/{deployment_id}/reject")
async def reject_deployment(
    deployment: Deployment = Depends(get_owned_deployment),
    orchestrator: DeploymentOrchestrator = Depends(get_orchestrator),
):
    try:
        return (await orchestrator.reject(deployment.id)).to_dict()
    except InvalidStateTransition as exc:
        raise _conflict(exc)


@router.post("/{deployment_id}/open-pr")
async def open_pr(
    deployment: Deployment = Depends(get_owned_deployment),
    client: DockerTesterClient = Depends(get_docker_tester),
):
    if not settings.ENABLE_OPEN_PR:
        raise HTTPException(status_code=404, detail="Opening pull requests is disabled")
    if deployment.state != DeploymentState.AWAITING_APPROVAL or not deployment.sandbox_id:
        raise HTTPException(status_code=409, detail="A pull request can only be opened while the agent's changes await approval")
    changes = await asyncio.to_thread(client.changes, deployment.sandbox_id)
    if not changes:
        raise HTTPException(status_code=409, detail="The agent made no changes")
    repo = deployment.repository
    try:
        return await open_pull_request(
            deployment.installation_id,
            repo["full_name"],
            repo.get("default_branch") or "main",
            deployment.commit_sha,
            f"agentcloud/fix-{deployment.id[:8]}",
            changes,
            "AgentCloud: deployment readiness fixes",
            "Changes proposed by the AgentCloud remediation agent so this repository can be built and deployed.",
        )
    except GitHubError:
        logger.exception("open-pr failed", extra={"deployment_id": deployment.id})
        raise HTTPException(status_code=502, detail="GitHub rejected the pull request (check contents/pull_requests write permissions)")


# -- secrets -------------------------------------------------------------------------

@router.get("/{deployment_id}/secrets")
async def list_secret_keys(deployment: Deployment = Depends(get_owned_deployment), secrets=Depends(get_secret_store)):
    keys = secrets.keys(deployment.id)
    return {"keys": keys, "missing": missing_secret_keys(deployment.analysis or {}, keys)}


@router.post("/{deployment_id}/secrets")
async def submit_secrets(
    body: SecretsRequest,
    deployment: Deployment = Depends(get_owned_deployment),
    secrets=Depends(get_secret_store),
    orchestrator: DeploymentOrchestrator = Depends(get_orchestrator),
    queue: PipelineQueue = Depends(get_pipeline_queue),
):
    if not body.values:
        raise HTTPException(status_code=400, detail="No values supplied")
    try:
        keys = secrets.set_many(deployment.id, body.values)
    except SecretsUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    updated = orchestrator.secrets_submitted(deployment.id)
    if updated.state == DeploymentState.CONFIGURATION_READY:
        queue.enqueue_run(deployment.id)
    # Only key names ever leave the server.
    return {"keys": keys, "missing": missing_secret_keys(updated.analysis or {}, keys), "state": updated.state}


# -- runtime control -------------------------------------------------------------------

@router.post("/{deployment_id}/stop")
async def stop_deployment(deployment: Deployment = Depends(get_owned_deployment), orchestrator: DeploymentOrchestrator = Depends(get_orchestrator)):
    try:
        return (await orchestrator.stop(deployment.id)).to_dict()
    except InvalidStateTransition as exc:
        raise _conflict(exc)


@router.post("/{deployment_id}/start")
async def start_deployment(deployment: Deployment = Depends(get_owned_deployment), orchestrator: DeploymentOrchestrator = Depends(get_orchestrator)):
    try:
        return (await orchestrator.start(deployment.id)).to_dict()
    except InvalidStateTransition as exc:
        raise _conflict(exc)


@router.post("/{deployment_id}/redeploy", status_code=202, dependencies=[Depends(rate_limited("deployments", lambda: settings.RATE_LIMIT_DEPLOYMENTS_PER_HOUR))])
async def redeploy(
    deployment: Deployment = Depends(get_owned_deployment),
    orchestrator: DeploymentOrchestrator = Depends(get_orchestrator),
    queue: PipelineQueue = Depends(get_pipeline_queue),
):
    try:
        updated = await orchestrator.prepare_redeploy(deployment.id)
    except InvalidStateTransition as exc:
        raise _conflict(exc)
    queue.enqueue_run(deployment.id)
    return updated.to_dict()


@router.delete("/{deployment_id}", status_code=204)
async def delete_deployment(deployment: Deployment = Depends(get_owned_deployment), orchestrator: DeploymentOrchestrator = Depends(get_orchestrator)):
    if deployment.state in IN_FLIGHT_STATES:
        raise HTTPException(status_code=409, detail="Wait for the pipeline to finish (or fail) before deleting")
    try:
        await orchestrator.destroy(deployment.id)
    except DockerTesterError:
        logger.exception("delete failed", extra={"deployment_id": deployment.id})
        raise HTTPException(status_code=502, detail="Could not remove the app container; try again")


@router.get("/{deployment_id}/logs")
async def deployment_logs(
    deployment: Deployment = Depends(get_owned_deployment),
    client: DockerTesterClient = Depends(get_docker_tester),
    tail: int = Query(default=200, ge=1, le=5000),
    follow: bool = False,
):
    if deployment.state not in {DeploymentState.RUNNING, DeploymentState.STOPPED}:
        raise HTTPException(status_code=409, detail="The app is not deployed")
    if not follow:
        try:
            return PlainTextResponse(await asyncio.to_thread(client.app_logs, deployment.slug, tail))
        except DockerTesterError:
            raise HTTPException(status_code=404, detail="App container not found")

    def relay():
        try:
            for line in client.stream(f"/apps/{deployment.slug}/logs", {"tail": tail, "follow": "true"}):
                yield f"{line}\n" if line else "\n"
        except DockerTesterError:
            yield "event: error\ndata: log stream unavailable\n\n"

    return StreamingResponse(relay(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})
