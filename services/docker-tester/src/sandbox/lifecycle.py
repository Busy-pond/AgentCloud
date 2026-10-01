"""SandboxLifecycle: Pure state machine and audit log for sandbox state transitions."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Callable
from sandbox.exceptions import InvalidStateTransitionError


class SandboxState(str, Enum):
    """Enumeration of all valid lifecycle states for a sandbox."""
    CREATED = "CREATED"
    PREPARING = "PREPARING"
    ANALYZING = "ANALYZING"
    PLANNING = "PLANNING"
    BUILDING = "BUILDING"
    STARTING = "STARTING"
    HEALTH_CHECK = "HEALTH_CHECK"
    RUNNING = "RUNNING"
    FUNCTIONAL_TEST = "FUNCTIONAL_TEST"
    LOAD_TEST = "LOAD_TEST"
    SCALING_TEST = "SCALING_TEST"
    COLLECTING = "COLLECTING"
    COMPLETED = "COMPLETED"
    TIMEOUT = "TIMEOUT"
    FAILED = "FAILED"
    CLEANING = "CLEANING"
    DESTROYED = "DESTROYED"


# Explicit transition map defining the state machine invariants
_ALLOWED_TRANSITIONS: dict[SandboxState, set[SandboxState]] = {
    SandboxState.CREATED: {
        SandboxState.PREPARING,
        SandboxState.ANALYZING,
        SandboxState.PLANNING,
        SandboxState.BUILDING,
        SandboxState.STARTING,
        SandboxState.FAILED,
        SandboxState.TIMEOUT,
    },
    SandboxState.PREPARING: {
        SandboxState.RUNNING,
        SandboxState.ANALYZING,
        SandboxState.PLANNING,
        SandboxState.BUILDING,
        SandboxState.STARTING,
        SandboxState.FAILED,
        SandboxState.TIMEOUT,
    },
    SandboxState.ANALYZING: {
        SandboxState.PLANNING,
        SandboxState.BUILDING,
        SandboxState.STARTING,
        SandboxState.RUNNING,
        SandboxState.FAILED,
        SandboxState.TIMEOUT,
    },
    SandboxState.PLANNING: {
        SandboxState.BUILDING,
        SandboxState.STARTING,
        SandboxState.RUNNING,
        SandboxState.FAILED,
        SandboxState.TIMEOUT,
    },
    SandboxState.BUILDING: {
        SandboxState.STARTING,
        SandboxState.RUNNING,
        SandboxState.HEALTH_CHECK,
        SandboxState.FUNCTIONAL_TEST,
        SandboxState.FAILED,
        SandboxState.TIMEOUT,
    },
    SandboxState.STARTING: {
        SandboxState.HEALTH_CHECK,
        SandboxState.RUNNING,
        SandboxState.FUNCTIONAL_TEST,
        SandboxState.FAILED,
        SandboxState.TIMEOUT,
    },
    SandboxState.HEALTH_CHECK: {
        SandboxState.RUNNING,
        SandboxState.FUNCTIONAL_TEST,
        SandboxState.LOAD_TEST,
        SandboxState.SCALING_TEST,
        SandboxState.COMPLETED,
        SandboxState.FAILED,
        SandboxState.TIMEOUT,
    },
    SandboxState.RUNNING: {
        SandboxState.COLLECTING,
        SandboxState.HEALTH_CHECK,
        SandboxState.FUNCTIONAL_TEST,
        SandboxState.LOAD_TEST,
        SandboxState.SCALING_TEST,
        SandboxState.COMPLETED,
        SandboxState.CLEANING,
        SandboxState.FAILED,
        SandboxState.TIMEOUT,
    },
    SandboxState.FUNCTIONAL_TEST: {
        SandboxState.LOAD_TEST,
        SandboxState.SCALING_TEST,
        SandboxState.COLLECTING,
        SandboxState.RUNNING,
        SandboxState.HEALTH_CHECK,
        SandboxState.COMPLETED,
        SandboxState.FAILED,
        SandboxState.TIMEOUT,
    },
    SandboxState.LOAD_TEST: {
        SandboxState.SCALING_TEST,
        SandboxState.FUNCTIONAL_TEST,
        SandboxState.COLLECTING,
        SandboxState.RUNNING,
        SandboxState.COMPLETED,
        SandboxState.FAILED,
        SandboxState.TIMEOUT,
    },
    SandboxState.SCALING_TEST: {
        SandboxState.COLLECTING,
        SandboxState.RUNNING,
        SandboxState.COMPLETED,
        SandboxState.FAILED,
        SandboxState.TIMEOUT,
    },
    SandboxState.COLLECTING: {
        SandboxState.RUNNING,
        SandboxState.FUNCTIONAL_TEST,
        SandboxState.LOAD_TEST,
        SandboxState.SCALING_TEST,
        SandboxState.COMPLETED,
        SandboxState.CLEANING,
        SandboxState.FAILED,
        SandboxState.TIMEOUT,
    },
    SandboxState.COMPLETED: {
        SandboxState.CLEANING,
        SandboxState.COLLECTING,
        SandboxState.FAILED,
        SandboxState.TIMEOUT,
    },
    SandboxState.TIMEOUT: {
        SandboxState.CLEANING,
    },
    SandboxState.FAILED: {
        SandboxState.CLEANING,
    },
    SandboxState.CLEANING: {
        SandboxState.DESTROYED,
        SandboxState.FAILED,
        SandboxState.TIMEOUT,
    },
    SandboxState.DESTROYED: set(),  # Terminal state: no outbound transitions permitted
}


@dataclass(frozen=True)
class TransitionRecord:
    """Immutable audit record of a single state machine hop."""
    sandbox_id: str
    from_state: SandboxState
    to_state: SandboxState
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    reason: str | None = None


class SandboxLifecycle:
    """State machine tracking and enforcing lifecycle transitions for a sandbox.
    
    This class is provider-agnostic and maintains a complete, ordered log
    of every state transition with UTC timestamps.
    """

    def __init__(self, sandbox_id: str, initial_state: SandboxState = SandboxState.CREATED) -> None:
        self._sandbox_id = sandbox_id
        self._current_state = initial_state
        self._history: list[TransitionRecord] = [
            TransitionRecord(
                sandbox_id=sandbox_id,
                from_state=initial_state,
                to_state=initial_state,
                reason="Initial state"
            )
        ]
        self._listeners: list[Any] = []

    @property
    def sandbox_id(self) -> str:
        """The identifier of the sandbox this lifecycle tracks."""
        return self._sandbox_id

    @property
    def current_state(self) -> SandboxState:
        """The current lifecycle state of the sandbox."""
        return self._current_state

    @property
    def history(self) -> list[TransitionRecord]:
        """Ordered history of all transitions recorded on this sandbox."""
        return list(self._history)

    @property
    def is_terminal(self) -> bool:
        """True if the sandbox has reached its terminal DESTROYED state."""
        return self._current_state == SandboxState.DESTROYED

    @property
    def is_failed(self) -> bool:
        """True if the sandbox is currently in the FAILED state."""
        return self._current_state in (SandboxState.FAILED, SandboxState.TIMEOUT)

    @property
    def is_active(self) -> bool:
        """True if the sandbox is in an active operational state."""
        return self._current_state not in (
            SandboxState.FAILED,
            SandboxState.TIMEOUT,
            SandboxState.CLEANING,
            SandboxState.DESTROYED,
        )

    def add_listener(self, callback: Any) -> None:
        """Register a callback for transition events."""
        self._listeners.append(callback)

    def get_timeline(self) -> list[Any]:
        """Build an ordered, gapless timeline with durations between events."""
        from sandbox.observability.models import SandboxLifecycleEvent

        events: list[SandboxLifecycleEvent] = []
        for i, record in enumerate(self._history):
            duration: float | None = None
            if i > 0:
                prev_record = self._history[i - 1]
                duration = max(0.0, round((record.timestamp - prev_record.timestamp).total_seconds(), 4))

            error_msg: str | None = None
            if record.to_state in (SandboxState.FAILED, SandboxState.TIMEOUT):
                error_msg = record.reason

            event = SandboxLifecycleEvent(
                sandbox_id=record.sandbox_id,
                state=record.to_state.value,
                timestamp=record.timestamp,
                duration=duration,
                message=record.reason,
                error=error_msg,
            )
            events.append(event)
        return events

    def transition_to(self, target_state: SandboxState, reason: str | None = None) -> TransitionRecord:
        """Attempt a transition to the target state.
        
        Args:
            target_state: Target SandboxState to move to.
            reason: Optional explanation or error message triggering the transition.
            
        Returns:
            TransitionRecord logging the transition.
            
        Raises:
            InvalidStateTransitionError: If the transition is illegal under the state machine rules.
        """
        allowed_targets = _ALLOWED_TRANSITIONS.get(self._current_state, set())

        if target_state not in allowed_targets:
            raise InvalidStateTransitionError(
                sandbox_id=self._sandbox_id,
                from_state=self._current_state.value,
                to_state=target_state.value,
                message=(
                    f"Invalid state transition for sandbox '{self._sandbox_id}': "
                    f"cannot move from {self._current_state.value} to {target_state.value}. "
                    f"Allowed next states: {[s.value for s in allowed_targets]}."
                )
            )

        from_state = self._current_state
        self._current_state = target_state
        record = TransitionRecord(
            sandbox_id=self._sandbox_id,
            from_state=from_state,
            to_state=target_state,
            reason=reason
        )
        self._history.append(record)

        # Notify any registered listeners
        if self._listeners:
            from sandbox.observability.models import SandboxLifecycleEvent
            prev_time = self._history[-2].timestamp if len(self._history) >= 2 else record.timestamp
            duration = max(0.0, round((record.timestamp - prev_time).total_seconds(), 4)) if len(self._history) >= 2 else None
            ev = SandboxLifecycleEvent(
                sandbox_id=record.sandbox_id,
                state=record.to_state.value,
                timestamp=record.timestamp,
                duration=duration,
                message=record.reason,
                error=record.reason if record.to_state in (SandboxState.FAILED, SandboxState.TIMEOUT) else None,
            )
            for listener in list(self._listeners):
                try:
                    listener(ev)
                except Exception:
                    pass

        return record
