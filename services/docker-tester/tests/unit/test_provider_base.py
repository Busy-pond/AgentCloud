"""Unit tests for SandboxProvider abstract base class and domain models."""

import pytest
from sandbox.base import SandboxProvider, ExecutionResult, SandboxMetrics, SandboxLogs


class TestSandboxProviderBase:
    def test_abstract_class_cannot_be_instantiated(self):
        with pytest.raises(TypeError) as exc_info:
            SandboxProvider()  # type: ignore
        assert "Can't instantiate abstract class SandboxProvider" in str(exc_info.value)

    def test_execution_result_dataclass(self):
        res = ExecutionResult(
            exit_code=0,
            stdout="hello\n",
            stderr="",
            duration_seconds=0.12,
            timed_out=False
        )
        assert res.exit_code == 0
        assert res.stdout == "hello\n"
        assert res.stderr == ""
        assert res.duration_seconds == 0.12
        assert res.timed_out is False

    def test_sandbox_metrics_dataclass(self):
        metrics = SandboxMetrics(
            cpu_percent=12.5,
            memory_usage_bytes=104857600,
            memory_limit_bytes=536870912,
            pids_count=4
        )
        assert metrics.cpu_percent == 12.5
        assert metrics.memory_usage_bytes == 104857600
        assert metrics.memory_limit_bytes == 536870912
        assert metrics.pids_count == 4
        assert metrics.timestamp is not None

    def test_sandbox_logs_combined(self):
        logs1 = SandboxLogs(stdout="out1\nout2", stderr="err1")
        assert logs1.combined == "out1\nout2\nerr1"

        logs_stdout_only = SandboxLogs(stdout="out only", stderr="")
        assert logs_stdout_only.combined == "out only"

        logs_stderr_only = SandboxLogs(stdout="", stderr="err only")
        assert logs_stderr_only.combined == "err only"
