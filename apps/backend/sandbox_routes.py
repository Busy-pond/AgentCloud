"""FastAPI REST endpoints and Server-Sent Events (SSE) stream for Sandbox Observability."""

from __future__ import annotations

import asyncio
import json
import logging
import sys
from pathlib import Path
from typing import AsyncGenerator

from fastapi import APIRouter, HTTPException, Query, Depends
from fastapi.responses import StreamingResponse

# Ensure services/docker-tester/src is on sys.path
docker_tester_src = Path(__file__).resolve().parents[2] / "services" / "docker-tester" / "src"
if str(docker_tester_src) not in sys.path:
    sys.path.insert(0, str(docker_tester_src))

from sandbox.exceptions import SandboxNotFoundError
from sandbox.manager import SandboxManager
from sandbox.observability.models import (
    SandboxSnapshot,
    SandboxMetrics,
    ProcessInfo,
    LogEvent,
    SandboxLifecycleEvent,
    SecurityState,
)

logger = logging.getLogger("agentcloud.backend.sandbox_routes")

router = APIRouter(prefix="/sandboxes", tags=["sandboxes"])

# Global shared manager instance for the backend service
_global_sandbox_manager: SandboxManager | None = None


def get_sandbox_manager() -> SandboxManager:
    """Dependency provider returning the singleton SandboxManager instance."""
    global _global_sandbox_manager
    if _global_sandbox_manager is None:
        _global_sandbox_manager = SandboxManager()
    return _global_sandbox_manager


def set_sandbox_manager(manager: SandboxManager) -> None:
    """Override singleton SandboxManager instance (useful for testing)."""
    global _global_sandbox_manager
    _global_sandbox_manager = manager


@router.get("/{sandbox_id}", response_model=SandboxSnapshot)
async def get_sandbox_snapshot(
    sandbox_id: str,
    manager: SandboxManager = Depends(get_sandbox_manager),
) -> SandboxSnapshot:
    """Fetch complete normalized real-time snapshot of the sandbox."""
    try:
        return manager.get_snapshot(sandbox_id)
    except SandboxNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error("Error retrieving snapshot for sandbox '%s': %s", sandbox_id, e)
        raise HTTPException(status_code=500, detail=f"Failed to fetch sandbox snapshot: {e}")


@router.get("/{sandbox_id}/metrics")
async def get_sandbox_metrics(
    sandbox_id: str,
    history: bool = Query(default=False, description="If true, returns historical samples list"),
    limit: int = Query(default=100, ge=1, le=1000),
    manager: SandboxManager = Depends(get_sandbox_manager),
) -> SandboxMetrics | list[SandboxMetrics]:
    """Fetch current metrics or recent historical telemetry metrics."""
    try:
        if history:
            return manager.get_metrics_history(sandbox_id, limit=limit)
        return manager.get_normalized_metrics(sandbox_id, sample_now=True)
    except SandboxNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error("Error fetching metrics for sandbox '%s': %s", sandbox_id, e)
        raise HTTPException(status_code=500, detail=f"Failed to fetch sandbox metrics: {e}")


@router.get("/{sandbox_id}/processes", response_model=list[ProcessInfo])
async def get_sandbox_processes(
    sandbox_id: str,
    manager: SandboxManager = Depends(get_sandbox_manager),
) -> list[ProcessInfo]:
    """Fetch sandbox-scoped process telemetry (never host processes)."""
    try:
        return manager.get_processes(sandbox_id)
    except SandboxNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error("Error fetching processes for sandbox '%s': %s", sandbox_id, e)
        raise HTTPException(status_code=500, detail=f"Failed to fetch sandbox processes: {e}")


@router.get("/{sandbox_id}/logs", response_model=list[LogEvent])
async def get_sandbox_logs(
    sandbox_id: str,
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    service: str | None = Query(default=None),
    level: str | None = Query(default=None),
    manager: SandboxManager = Depends(get_sandbox_manager),
) -> list[LogEvent]:
    """Fetch structured, paginated log events."""
    try:
        return manager.get_structured_logs(
            sandbox_id=sandbox_id,
            limit=limit,
            offset=offset,
            service=service,
            level=level,
        )
    except SandboxNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error("Error fetching logs for sandbox '%s': %s", sandbox_id, e)
        raise HTTPException(status_code=500, detail=f"Failed to fetch sandbox logs: {e}")


@router.get("/{sandbox_id}/timeline", response_model=list[SandboxLifecycleEvent])
async def get_sandbox_timeline(
    sandbox_id: str,
    manager: SandboxManager = Depends(get_sandbox_manager),
) -> list[SandboxLifecycleEvent]:
    """Fetch ordered lifecycle events with calculated elapsed durations."""
    try:
        return manager.get_timeline(sandbox_id)
    except SandboxNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error("Error fetching timeline for sandbox '%s': %s", sandbox_id, e)
        raise HTTPException(status_code=500, detail=f"Failed to fetch sandbox timeline: {e}")


@router.get("/{sandbox_id}/security", response_model=SecurityState)
async def get_sandbox_security(
    sandbox_id: str,
    manager: SandboxManager = Depends(get_sandbox_manager),
) -> SecurityState:
    """Fetch enforced security posture and isolation bounds."""
    try:
        return manager.get_security_state(sandbox_id)
    except SandboxNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error("Error fetching security state for sandbox '%s': %s", sandbox_id, e)
        raise HTTPException(status_code=500, detail=f"Failed to fetch security state: {e}")


METRICS_SAMPLE_INTERVAL_SECONDS = 1.0  # Normalized, throttled 1-second interval


async def sse_event_generator(
    sandbox_id: str,
    manager: SandboxManager,
) -> AsyncGenerator[str, None]:
    """Stream normalized SSE events to the client.
    
    Emits events for state changes, metrics samples, logs, health changes,
    security posture, and threshold resource warnings.
    """
    store = manager.get_observability_store()
    queue = store.subscribe(sandbox_id)

    try:
        # 1. Send initial snapshot & security events upon connection
        try:
            snapshot = manager.get_snapshot(sandbox_id)
            yield f"event: snapshot\ndata: {json.dumps(snapshot.model_dump(mode='json'))}\n\n"
        except Exception:
            pass

        last_sample_time = 0.0

        while True:
            # Check if active sandbox should sample periodic metrics
            now = asyncio.get_event_loop().time()
            if now - last_sample_time >= METRICS_SAMPLE_INTERVAL_SECONDS:
                last_sample_time = now
                try:
                    if sandbox_id in manager.active_sandbox_ids:
                        manager.get_normalized_metrics(sandbox_id, sample_now=True)
                except Exception:
                    pass

            # Await next queued event or timeout for heartbeat keepalive
            try:
                msg = await asyncio.wait_for(queue.get(), timeout=2.0)
                event_name = msg.get("event", "message")
                event_data = json.dumps(msg.get("data", {}))
                yield f"event: {event_name}\ndata: {event_data}\n\n"
            except asyncio.TimeoutError:
                # SSE keepalive comment to keep connection alive
                yield ": keepalive\n\n"

            # Check if lifecycle reached terminal state and queue is empty
            lifecycle = manager.get_lifecycle(sandbox_id)
            if lifecycle and lifecycle.is_terminal and queue.empty():
                # Emit final terminal event
                yield f"event: terminal\ndata: {json.dumps({'sandbox_id': sandbox_id, 'state': 'DESTROYED'})}\n\n"
                break

    except asyncio.CancelledError:
        logger.debug("SSE client disconnected for sandbox '%s'", sandbox_id)
    finally:
        store.unsubscribe(sandbox_id, queue)


@router.get("/{sandbox_id}/events")
async def stream_sandbox_events(
    sandbox_id: str,
    manager: SandboxManager = Depends(get_sandbox_manager),
) -> StreamingResponse:
    """Server-Sent Events (SSE) stream delivering real-time normalized telemetry."""
    # Verify sandbox exists or was previously registered
    if manager.get_lifecycle(sandbox_id) is None and manager.get_observability_store().get_final_snapshot(sandbox_id) is None:
        raise HTTPException(status_code=404, detail=f"Sandbox '{sandbox_id}' not found.")

    return StreamingResponse(
        sse_event_generator(sandbox_id, manager),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
