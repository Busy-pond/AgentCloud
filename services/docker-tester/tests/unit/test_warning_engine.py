"""Unit tests for WarningEngine threshold crossings."""

import pytest
from sandbox.observability.models import (
    CpuMetrics,
    MemoryMetrics,
    ProcessMetrics,
    NetworkMetrics,
    RuntimeMetrics,
    SandboxMetrics,
)
from sandbox.observability.warning_engine import WarningEngine, WarningConfig


class TestWarningEngine:
    def test_cpu_threshold_boundary_and_below(self):
        engine = WarningEngine(WarningConfig(cpu_warning_percent=85.0))

        # 1. Just below boundary (84.9%) -> No warning
        below_metrics = SandboxMetrics(
            sandbox_id="sbx-1",
            cpu=CpuMetrics(percent=84.9, limit=1.0),
        )
        warnings = engine.evaluate(below_metrics)
        assert len(warnings) == 0

        # 2. At exact boundary (85.0%) -> Warning emitted
        boundary_metrics = SandboxMetrics(
            sandbox_id="sbx-1",
            cpu=CpuMetrics(percent=85.0, limit=1.0),
        )
        warnings = engine.evaluate(boundary_metrics)
        assert len(warnings) == 1
        assert warnings[0].resource == "cpu"
        assert warnings[0].current == 85.0
        assert warnings[0].limit == 85.0

    def test_memory_threshold_crossing(self):
        engine = WarningEngine(WarningConfig(memory_warning_percent=90.0))

        # Memory at 92.5%
        metrics = SandboxMetrics(
            sandbox_id="sbx-2",
            memory=MemoryMetrics(used_bytes=9250, limit_bytes=10000, percent=92.5),
        )
        warnings = engine.evaluate(metrics)
        assert len(warnings) == 1
        assert warnings[0].resource == "memory"
        assert warnings[0].current == 92.5

    def test_process_and_timeout_warnings_with_listener(self):
        engine = WarningEngine(
            WarningConfig(process_warning_percent=75.0, timeout_warning_seconds=3.0)
        )
        received_warnings = []
        engine.add_listener(lambda w: received_warnings.append(w))

        metrics = SandboxMetrics(
            sandbox_id="sbx-3",
            processes=ProcessMetrics(count=8, limit=10),  # 80% >= 75%
            runtime=RuntimeMetrics(elapsed_seconds=28.0, timeout_seconds=30.0, remaining_seconds=2.0),  # 2s <= 3s
        )

        warnings = engine.evaluate(metrics)
        assert len(warnings) == 2
        resources = [w.resource for w in warnings]
        assert "processes" in resources
        assert "timeout" in resources

        # Check listener was notified
        assert len(received_warnings) == 2
