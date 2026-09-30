"""ObservabilityStore: Thread-safe in-memory retention and event pub/sub for sandboxes."""

import asyncio
import logging
import threading
from datetime import datetime, timezone
from typing import Any, AsyncGenerator

from sandbox.observability.models import (
    SandboxMetrics,
    LogEvent,
    ResourceWarningEvent,
    SandboxLifecycleEvent,
    SecurityState,
    SandboxSnapshot,
    ProcessInfo,
    ServiceHealth,
    SnapshotRuntime,
    SnapshotResources,
    SnapshotHealth,
    SnapshotNetwork,
)

logger = logging.getLogger("agentcloud.sandbox.observability.store")


class ObservabilityStore:
    """Central in-memory store for sandbox telemetry, historical logs, and real-time SSE pub/sub.
    
    Adheres strictly to the project's in-memory data retention convention.
    """

    def __init__(self, max_metrics_history: int = 1000) -> None:
        self._lock = threading.RLock()
        self._max_metrics = max_metrics_history
        self._metrics_history: dict[str, list[SandboxMetrics]] = {}
        self._logs_history: dict[str, list[LogEvent]] = {}
        self._warnings_history: dict[str, list[ResourceWarningEvent]] = {}
        self._security_history: dict[str, SecurityState] = {}
        self._final_snapshots: dict[str, SandboxSnapshot] = {}
        self._created_timestamps: dict[str, datetime] = {}
        self._started_timestamps: dict[str, datetime] = {}
        
        # Async subscriber queues for SSE streaming: sandbox_id -> set of asyncio.Queue
        self._subscribers: dict[str, set[asyncio.Queue]] = {}

    def record_created(self, sandbox_id: str, timestamp: datetime | None = None) -> None:
        """Record initial creation timestamp of a sandbox."""
        with self._lock:
            dt = timestamp or datetime.now(timezone.utc)
            self._created_timestamps[sandbox_id] = dt
            if sandbox_id not in self._metrics_history:
                self._metrics_history[sandbox_id] = []
            if sandbox_id not in self._logs_history:
                self._logs_history[sandbox_id] = []
            if sandbox_id not in self._warnings_history:
                self._warnings_history[sandbox_id] = []

    def record_started(self, sandbox_id: str, timestamp: datetime | None = None) -> None:
        """Record when execution in sandbox starts."""
        with self._lock:
            dt = timestamp or datetime.now(timezone.utc)
            self._started_timestamps[sandbox_id] = dt

    def get_created_at(self, sandbox_id: str) -> datetime:
        with self._lock:
            return self._created_timestamps.get(sandbox_id, datetime.now(timezone.utc))

    def get_started_at(self, sandbox_id: str) -> datetime | None:
        with self._lock:
            return self._started_timestamps.get(sandbox_id)

    def record_metrics(self, metrics: SandboxMetrics) -> None:
        """Record a normalized metrics sample and broadcast to SSE subscribers."""
        with self._lock:
            sid = metrics.sandbox_id
            if sid not in self._metrics_history:
                self._metrics_history[sid] = []
            history = self._metrics_history[sid]
            history.append(metrics)
            if len(history) > self._max_metrics:
                history.pop(0)

        self._broadcast_event(metrics.sandbox_id, "metrics", metrics.model_dump(mode="json"))

    def get_metrics_history(self, sandbox_id: str, limit: int | None = None) -> list[SandboxMetrics]:
        """Retrieve recent metrics history for a sandbox."""
        with self._lock:
            history = self._metrics_history.get(sandbox_id, [])
            if limit is not None and limit > 0:
                return list(history[-limit:])
            return list(history)

    def get_latest_metrics(self, sandbox_id: str) -> SandboxMetrics | None:
        """Retrieve most recent metrics sample."""
        with self._lock:
            history = self._metrics_history.get(sandbox_id, [])
            return history[-1] if history else None

    def record_logs(self, sandbox_id: str, log_events: list[LogEvent]) -> None:
        """Append log events and broadcast each new event."""
        if not log_events:
            return

        with self._lock:
            if sandbox_id not in self._logs_history:
                self._logs_history[sandbox_id] = []
            self._logs_history[sandbox_id].extend(log_events)

        for event in log_events:
            self._broadcast_event(sandbox_id, "log", event.model_dump(mode="json"))

    def get_logs(
        self,
        sandbox_id: str,
        limit: int = 100,
        offset: int = 0,
        service: str | None = None,
        level: str | None = None,
    ) -> list[LogEvent]:
        """Paginated retrieval of structured log events."""
        with self._lock:
            logs = self._logs_history.get(sandbox_id, [])
            filtered = logs
            if service:
                filtered = [l for l in filtered if l.service == service]
            if level:
                filtered = [l for l in filtered if l.level == level.upper()]
            return filtered[offset : offset + limit]

    def record_warning(self, warning: ResourceWarningEvent) -> None:
        """Record a resource warning event and broadcast to subscribers."""
        with self._lock:
            sid = warning.sandbox_id
            if sid not in self._warnings_history:
                self._warnings_history[sid] = []
            self._warnings_history[sid].append(warning)

        self._broadcast_event(warning.sandbox_id, "resource_warning", warning.model_dump(mode="json"))

    def get_warnings(self, sandbox_id: str) -> list[ResourceWarningEvent]:
        with self._lock:
            return list(self._warnings_history.get(sandbox_id, []))

    def record_security_state(self, sandbox_id: str, state: SecurityState) -> None:
        """Store security posture and broadcast changes."""
        with self._lock:
            self._security_history[sandbox_id] = state

        self._broadcast_event(sandbox_id, "security", state.model_dump(mode="json"))

    def get_security_state(self, sandbox_id: str) -> SecurityState | None:
        with self._lock:
            return self._security_history.get(sandbox_id)

    def record_lifecycle_event(self, event: SandboxLifecycleEvent) -> None:
        """Broadcast lifecycle state change event to subscribers."""
        self._broadcast_event(event.sandbox_id, "state_change", event.model_dump(mode="json"))

    def record_final_snapshot(self, snapshot: SandboxSnapshot) -> None:
        """Store final snapshot for post-teardown queries."""
        with self._lock:
            self._final_snapshots[snapshot.sandbox_id] = snapshot

    def get_final_snapshot(self, sandbox_id: str) -> SandboxSnapshot | None:
        with self._lock:
            return self._final_snapshots.get(sandbox_id)

    def subscribe(self, sandbox_id: str) -> asyncio.Queue:
        """Subscribe to real-time events for a specific sandbox."""
        queue: asyncio.Queue = asyncio.Queue()
        with self._lock:
            if sandbox_id not in self._subscribers:
                self._subscribers[sandbox_id] = set()
            self._subscribers[sandbox_id].add(queue)
        return queue

    def unsubscribe(self, sandbox_id: str, queue: asyncio.Queue) -> None:
        """Unsubscribe queue from events."""
        with self._lock:
            subs = self._subscribers.get(sandbox_id)
            if subs and queue in subs:
                subs.remove(queue)
                if not subs:
                    self._subscribers.pop(sandbox_id, None)

    def _broadcast_event(self, sandbox_id: str, event_type: str, data: dict[str, Any]) -> None:
        """Deliver normalized event message payload to all active subscriber queues."""
        payload = {
            "event": event_type,
            "data": data,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        with self._lock:
            subs = list(self._subscribers.get(sandbox_id, []))

        for q in subs:
            try:
                q.put_nowait(payload)
            except Exception:
                pass
