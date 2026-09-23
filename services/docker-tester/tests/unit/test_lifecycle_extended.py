"""Unit tests for extended SandboxLifecycle states, gapless timeline, and event emission."""

import time
import pytest
from sandbox.lifecycle import SandboxLifecycle, SandboxState
from sandbox.observability.models import SandboxLifecycleEvent


class TestLifecycleExtended:
    def test_extended_test_stages_happy_path(self):
        lc = SandboxLifecycle("sbx-stages")

        stages = [
            (SandboxState.ANALYZING, "Analyzing repository"),
            (SandboxState.PLANNING, "Planning test strategy"),
            (SandboxState.BUILDING, "Building Docker images"),
            (SandboxState.STARTING, "Starting container services"),
            (SandboxState.HEALTH_CHECK, "Running health probes"),
            (SandboxState.FUNCTIONAL_TEST, "Executing integration test suite"),
            (SandboxState.LOAD_TEST, "Running load tests"),
            (SandboxState.SCALING_TEST, "Testing scaling boundaries"),
            (SandboxState.COLLECTING, "Gathering coverage and performance telemetry"),
            (SandboxState.COMPLETED, "All test stages passed"),
            (SandboxState.CLEANING, "Initiating sandbox teardown"),
            (SandboxState.DESTROYED, "Cleanup complete"),
        ]

        for target_state, reason in stages:
            lc.transition_to(target_state, reason=reason)

        assert lc.current_state == SandboxState.DESTROYED
        assert lc.is_terminal is True

        # Test gapless timeline
        timeline = lc.get_timeline()
        assert len(timeline) == len(stages) + 1  # Including initial CREATED
        assert timeline[0].state == "CREATED"
        assert timeline[0].duration is None

        for i in range(1, len(timeline)):
            event = timeline[i]
            assert isinstance(event, SandboxLifecycleEvent)
            assert event.sandbox_id == "sbx-stages"
            assert event.duration is not None
            assert event.duration >= 0.0

    def test_timeout_transition_routing(self):
        lc = SandboxLifecycle("sbx-timeout")
        lc.transition_to(SandboxState.PREPARING)
        lc.transition_to(SandboxState.RUNNING)
        lc.transition_to(SandboxState.TIMEOUT, reason="Execution exceeded 30s deadline")

        assert lc.current_state == SandboxState.TIMEOUT
        assert lc.is_failed is True

        lc.transition_to(SandboxState.CLEANING, reason="Cleaning timed out sandbox")
        lc.transition_to(SandboxState.DESTROYED, reason="Destroyed")

        timeline = lc.get_timeline()
        timeout_event = next(e for e in timeline if e.state == "TIMEOUT")
        assert timeout_event.error == "Execution exceeded 30s deadline"

    def test_lifecycle_event_listener_emission(self):
        lc = SandboxLifecycle("sbx-listen")
        emitted_events = []

        lc.add_listener(lambda ev: emitted_events.append(ev))

        lc.transition_to(SandboxState.PREPARING, reason="Starting container")
        lc.transition_to(SandboxState.RUNNING, reason="Ready")

        assert len(emitted_events) == 2
        assert emitted_events[0].state == "PREPARING"
        assert emitted_events[0].message == "Starting container"
        assert emitted_events[1].state == "RUNNING"
