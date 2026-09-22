"""SandboxLifecycle: Pure state machine and audit log for sandbox state transitions."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from sandbox.exceptions import InvalidStateTransitionError


class SandboxState(str, Enum):
    """Enumeration of all valid lifecycle states for a sandbox."""
    CREATED = "CREATED"
    PREPARING = "PREPARING"
    RUNNING = "RUNNING"
    COLLECTING = "COLLECTING"
    FAILED = "FAILED"
    CLEANING = "CLEANING"
    DESTROYED = "DESTROYED"


# Explicit transition map defining the state machine invariants
_ALLOWED_TRANSITIONS: dict[SandboxState, set[SandboxState]] = {
    SandboxState.CREATED: {SandboxState.PREPARING, SandboxState.FAILED},
    SandboxState.PREPARING: {SandboxState.RUNNING, SandboxState.FAILED},
    SandboxState.RUNNING: {SandboxState.COLLECTING, SandboxState.CLEANING, SandboxState.FAILED},
    SandboxState.COLLECTING: {SandboxState.RUNNING, SandboxState.CLEANING, SandboxState.FAILED},
    SandboxState.FAILED: {SandboxState.CLEANING},
    SandboxState.CLEANING: {SandboxState.DESTROYED, SandboxState.FAILED},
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
        return self._current_state == SandboxState.FAILED

    @property
    def is_active(self) -> bool:
        """True if the sandbox is in an active operational state."""
        return self._current_state in (
            SandboxState.CREATED,
            SandboxState.PREPARING,
            SandboxState.RUNNING,
            SandboxState.COLLECTING
        )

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
        return record
