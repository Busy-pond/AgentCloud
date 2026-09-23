"""Unit tests for Phase 1 Normalized Observability Models."""

import pytest
from datetime import datetime, timezone
from pydantic import ValidationError

from sandbox.observability.models import (
    CpuMetrics,
    MemoryMetrics,
    ProcessMetrics,
    NetworkMetrics,
    RuntimeMetrics,
    SandboxMetrics,
    ProcessInfo,
    ServiceHealth,
    SecurityState,
    LogEvent,
    ResourceWarningEvent,
    SandboxLifecycleEvent,
    SandboxSnapshot,
)


class TestObservabilityModels:
    def test_cpu_metrics_validation(self):
        # Valid
        cpu = CpuMetrics(percent=45.5, limit=2.0)
        assert cpu.percent == 45.5
        assert cpu.limit == 2.0

        # Defaults to None (never fabricated)
        empty_cpu = CpuMetrics()
        assert empty_cpu.percent is None
        assert empty_cpu.limit is None

        # Negative percent rejected
        with pytest.raises(ValidationError):
            CpuMetrics(percent=-1.0)

        # Zero or negative limit rejected
        with pytest.raises(ValidationError):
            CpuMetrics(limit=0.0)

    def test_memory_metrics_validation(self):
        # Valid bytes
        mem = MemoryMetrics(used_bytes=1048576, limit_bytes=536870912, percent=0.2)
        assert mem.used_bytes == 1048576
        assert mem.limit_bytes == 536870912
        assert mem.percent == 0.2

        # Defaults
        empty_mem = MemoryMetrics()
        assert empty_mem.used_bytes is None
        assert empty_mem.limit_bytes is None
        assert empty_mem.percent is None

        # Negative bytes rejected
        with pytest.raises(ValidationError):
            MemoryMetrics(used_bytes=-50)

    def test_sandbox_metrics_composition(self):
        metrics = SandboxMetrics(
            sandbox_id="sbx-123",
            cpu=CpuMetrics(percent=12.5, limit=1.0),
            memory=MemoryMetrics(used_bytes=67108864, limit_bytes=268435456, percent=25.0),
            processes=ProcessMetrics(count=5, limit=50),
            network=NetworkMetrics(rx_bytes=1024, tx_bytes=2048),
            runtime=RuntimeMetrics(elapsed_seconds=3.5, timeout_seconds=30.0, remaining_seconds=26.5),
        )
        assert metrics.sandbox_id == "sbx-123"
        assert metrics.cpu.percent == 12.5
        assert metrics.memory.used_bytes == 67108864
        assert metrics.processes.count == 5
        assert metrics.network.rx_bytes == 1024
        assert metrics.runtime.remaining_seconds == 26.5
        assert isinstance(metrics.timestamp, datetime)

    def test_process_info_validation(self):
        p = ProcessInfo(pid=101, command="python app.py", cpu_percent=5.0, memory_bytes=20971520, status="running")
        assert p.pid == 101
        assert p.command == "python app.py"
        assert p.cpu_percent == 5.0
        assert p.memory_bytes == 20971520
        assert p.status == "running"

        # PID must be >= 1
        with pytest.raises(ValidationError):
            ProcessInfo(pid=0, command="init")

    def test_service_health_validation(self):
        health = ServiceHealth(service="web", status="running", health="healthy", restart_count=0)
        assert health.service == "web"
        assert health.status == "running"
        assert health.health == "healthy"
        assert health.restart_count == 0

        # Invalid status rejected
        with pytest.raises(ValidationError):
            ServiceHealth(service="web", status="invalid_status")

    def test_security_state_validation(self):
        sec = SecurityState(
            network_isolated="enabled",
            privileged="disabled",
            docker_socket_available="unavailable",
            resource_limits_active="enabled",
            filesystem_restricted="enabled",
            timeout_active="enabled",
        )
        assert sec.network_isolated == "enabled"
        assert sec.privileged == "disabled"
        assert sec.docker_socket_available == "unavailable"

        # Invalid control status rejected
        with pytest.raises(ValidationError):
            SecurityState(network_isolated="invalid_enum")

    def test_log_event_validation(self):
        log = LogEvent(
            sandbox_id="sbx-test",
            service="backend",
            stream="stdout",
            level="INFO",
            message="Server listening on port 8080"
        )
        assert log.sandbox_id == "sbx-test"
        assert log.level == "INFO"
        assert log.stream == "stdout"
        assert log.message == "Server listening on port 8080"

        # Invalid stream rejected
        with pytest.raises(ValidationError):
            LogEvent(sandbox_id="sbx-test", stream="custom_stream", message="msg")

    def test_resource_warning_event(self):
        warn = ResourceWarningEvent(
            sandbox_id="sbx-warn",
            resource="memory",
            current=92.5,
            limit=85.0,
            message="Memory usage reached 92.5% (threshold: 85.0%)"
        )
        assert warn.sandbox_id == "sbx-warn"
        assert warn.resource == "memory"
        assert warn.current == 92.5
        assert warn.limit == 85.0

    def test_sandbox_snapshot(self):
        snapshot = SandboxSnapshot(
            sandbox_id="sbx-snap",
            state="RUNNING",
            created_at=datetime.now(timezone.utc),
            started_at=datetime.now(timezone.utc),
            security=SecurityState(privileged="disabled", docker_socket_available="unavailable")
        )
        assert snapshot.sandbox_id == "sbx-snap"
        assert snapshot.state == "RUNNING"
        assert snapshot.security.privileged == "disabled"
        assert snapshot.health.overall == "unknown"
