"""Unit tests for SandboxLifecycle."""

import pytest
from datetime import datetime, timezone
from sandbox.lifecycle import SandboxLifecycle, SandboxState
from sandbox.exceptions import InvalidStateTransitionError


class TestSandboxLifecycle:
    def test_initial_state_is_created(self):
        lifecycle = SandboxLifecycle("sbx-123")
        assert lifecycle.sandbox_id == "sbx-123"
        assert lifecycle.current_state == SandboxState.CREATED
        assert lifecycle.is_terminal is False
        assert lifecycle.is_failed is False
        assert lifecycle.is_active is True
        assert len(lifecycle.history) == 1
        assert lifecycle.history[0].from_state == SandboxState.CREATED
        assert lifecycle.history[0].to_state == SandboxState.CREATED

    def test_valid_happy_path_pipeline(self):
        lifecycle = SandboxLifecycle("sbx-happy")
        
        # CREATED -> PREPARING
        t1 = lifecycle.transition_to(SandboxState.PREPARING, reason="Preparing sandbox container")
        assert lifecycle.current_state == SandboxState.PREPARING
        assert t1.from_state == SandboxState.CREATED
        assert t1.to_state == SandboxState.PREPARING
        assert t1.reason == "Preparing sandbox container"

        # PREPARING -> RUNNING
        t2 = lifecycle.transition_to(SandboxState.RUNNING, reason="Container running")
        assert lifecycle.current_state == SandboxState.RUNNING

        # RUNNING -> COLLECTING
        t3 = lifecycle.transition_to(SandboxState.COLLECTING, reason="Pulling metrics")
        assert lifecycle.current_state == SandboxState.COLLECTING

        # COLLECTING -> RUNNING (subsequent execution)
        t4 = lifecycle.transition_to(SandboxState.RUNNING, reason="Executing next command")
        assert lifecycle.current_state == SandboxState.RUNNING

        # RUNNING -> CLEANING
        t5 = lifecycle.transition_to(SandboxState.CLEANING, reason="Teardown initiated")
        assert lifecycle.current_state == SandboxState.CLEANING
        assert lifecycle.is_terminal is False

        # CLEANING -> DESTROYED
        t6 = lifecycle.transition_to(SandboxState.DESTROYED, reason="Teardown complete")
        assert lifecycle.current_state == SandboxState.DESTROYED
        assert lifecycle.is_terminal is True
        assert lifecycle.is_active is False

        # Verify full history has all hops
        assert len(lifecycle.history) == 7
        states = [h.to_state for h in lifecycle.history]
        assert states == [
            SandboxState.CREATED,
            SandboxState.PREPARING,
            SandboxState.RUNNING,
            SandboxState.COLLECTING,
            SandboxState.RUNNING,
            SandboxState.CLEANING,
            SandboxState.DESTROYED,
        ]

    @pytest.mark.parametrize("mid_state", [
        SandboxState.CREATED,
        SandboxState.PREPARING,
        SandboxState.RUNNING,
        SandboxState.COLLECTING,
    ])
    def test_failed_routing_to_cleanup_and_destroy(self, mid_state):
        lifecycle = SandboxLifecycle("sbx-fail")
        
        # Advance to mid_state
        if mid_state == SandboxState.PREPARING:
            lifecycle.transition_to(SandboxState.PREPARING)
        elif mid_state == SandboxState.RUNNING:
            lifecycle.transition_to(SandboxState.PREPARING)
            lifecycle.transition_to(SandboxState.RUNNING)
        elif mid_state == SandboxState.COLLECTING:
            lifecycle.transition_to(SandboxState.PREPARING)
            lifecycle.transition_to(SandboxState.RUNNING)
            lifecycle.transition_to(SandboxState.COLLECTING)

        # Transition to FAILED from arbitrary mid-pipeline state
        lifecycle.transition_to(SandboxState.FAILED, reason="Simulated failure")
        assert lifecycle.current_state == SandboxState.FAILED
        assert lifecycle.is_failed is True
        assert lifecycle.is_terminal is False

        # From FAILED, must route to CLEANING
        lifecycle.transition_to(SandboxState.CLEANING, reason="Cleaning after failure")
        assert lifecycle.current_state == SandboxState.CLEANING

        # From CLEANING, to DESTROYED
        lifecycle.transition_to(SandboxState.DESTROYED, reason="Cleanup finished")
        assert lifecycle.current_state == SandboxState.DESTROYED
        assert lifecycle.is_terminal is True

    @pytest.mark.parametrize("invalid_from_to", [
        (SandboxState.CREATED, SandboxState.RUNNING),
        (SandboxState.CREATED, SandboxState.COLLECTING),
        (SandboxState.CREATED, SandboxState.CLEANING),
        (SandboxState.CREATED, SandboxState.DESTROYED),
        (SandboxState.PREPARING, SandboxState.CREATED),
        (SandboxState.PREPARING, SandboxState.COLLECTING),
        (SandboxState.PREPARING, SandboxState.DESTROYED),
        (SandboxState.RUNNING, SandboxState.CREATED),
        (SandboxState.RUNNING, SandboxState.PREPARING),
        (SandboxState.RUNNING, SandboxState.DESTROYED),
        (SandboxState.COLLECTING, SandboxState.CREATED),
        (SandboxState.COLLECTING, SandboxState.PREPARING),
        (SandboxState.COLLECTING, SandboxState.DESTROYED),
        (SandboxState.FAILED, SandboxState.RUNNING),
        (SandboxState.FAILED, SandboxState.PREPARING),
        (SandboxState.FAILED, SandboxState.DESTROYED),  # Must route through CLEANING first
        (SandboxState.DESTROYED, SandboxState.CREATED),
        (SandboxState.DESTROYED, SandboxState.PREPARING),
        (SandboxState.DESTROYED, SandboxState.RUNNING),
        (SandboxState.DESTROYED, SandboxState.COLLECTING),
        (SandboxState.DESTROYED, SandboxState.CLEANING),
        (SandboxState.DESTROYED, SandboxState.FAILED),
        (SandboxState.DESTROYED, SandboxState.DESTROYED),
    ])
    def test_invalid_state_transitions_raise(self, invalid_from_to):
        from_state, to_state = invalid_from_to
        lifecycle = SandboxLifecycle("sbx-invalid", initial_state=from_state)
        
        with pytest.raises(InvalidStateTransitionError) as exc_info:
            lifecycle.transition_to(to_state)
        
        assert exc_info.value.sandbox_id == "sbx-invalid"
        assert exc_info.value.from_state == from_state.value
        assert exc_info.value.to_state == to_state.value

    def test_transition_log_captures_all_metadata(self):
        lifecycle = SandboxLifecycle("sbx-audit")
        t = lifecycle.transition_to(SandboxState.PREPARING, reason="Audit check")
        
        assert t.sandbox_id == "sbx-audit"
        assert t.from_state == SandboxState.CREATED
        assert t.to_state == SandboxState.PREPARING
        assert t.reason == "Audit check"
        assert isinstance(t.timestamp, datetime)
        assert t.timestamp.tzinfo is not None  # UTC tz-aware
