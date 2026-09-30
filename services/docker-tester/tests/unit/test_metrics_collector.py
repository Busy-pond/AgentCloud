"""Unit tests for MetricsCollector."""

import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import MagicMock

from sandbox.config import SandboxConfig
from sandbox.observability.metrics_collector import MetricsCollector


class TestMetricsCollector:
    def test_normalize_full_stats(self):
        stats = {
            "cpu_stats": {
                "cpu_usage": {"total_usage": 500000000},
                "system_cpu_usage": 2000000000,
                "online_cpus": 4,
            },
            "precpu_stats": {
                "cpu_usage": {"total_usage": 250000000},
                "system_cpu_usage": 1000000000,
            },
            "memory_stats": {
                "usage": 134217728,  # 128 MB
                "limit": 536870912,  # 512 MB
                "stats": {"inactive_file": 33554432},  # 32 MB -> net 96 MB (100663296 bytes)
            },
            "pids_stats": {
                "current": 12,
            },
            "networks": {
                "eth0": {"rx_bytes": 1024, "tx_bytes": 2048},
                "eth1": {"rx_bytes": 512, "tx_bytes": 512},
            },
        }

        config = SandboxConfig(
            cpu_limit=2.0,
            memory_limit="512m",
            pids_limit=50,
            execution_timeout_seconds=60,
        )

        started_at = datetime.now(timezone.utc) - timedelta(seconds=10)

        metrics = MetricsCollector.normalize_stats("sbx-full", stats, config=config, started_at=started_at)

        assert metrics.sandbox_id == "sbx-full"
        assert metrics.cpu.percent == 100.0  # (250M / 1000M) * 4 cpus * 100
        assert metrics.cpu.limit == 2.0
        assert metrics.memory.used_bytes == 100663296  # 128MB - 32MB cache
        assert metrics.memory.limit_bytes == 536870912
        assert metrics.memory.percent == 18.75  # 96MB / 512MB
        assert metrics.processes.count == 12
        assert metrics.processes.limit == 50
        assert metrics.network.rx_bytes == 1536
        assert metrics.network.tx_bytes == 2560
        assert metrics.runtime.elapsed_seconds is not None
        assert 9.0 <= metrics.runtime.elapsed_seconds <= 12.0
        assert metrics.runtime.timeout_seconds == 60.0
        assert 48.0 <= metrics.runtime.remaining_seconds <= 51.0

    def test_normalize_partial_and_missing_stats(self):
        # Stats with missing cpu_stats, empty memory, no networks, no pids
        partial_stats = {
            "cpu_stats": {},
            "precpu_stats": {},
        }

        metrics = MetricsCollector.normalize_stats("sbx-partial", partial_stats, config=None, started_at=None)

        assert metrics.sandbox_id == "sbx-partial"
        assert metrics.cpu.percent is None
        assert metrics.cpu.limit is None
        assert metrics.memory.used_bytes is None
        assert metrics.memory.limit_bytes is None
        assert metrics.memory.percent is None
        assert metrics.processes.count is None
        assert metrics.network.rx_bytes is None
        assert metrics.network.tx_bytes is None
        assert metrics.runtime.elapsed_seconds is None

    def test_normalize_none_stats(self):
        config = SandboxConfig(memory_limit="256m", pids_limit=30, execution_timeout_seconds=20)
        metrics = MetricsCollector.normalize_stats("sbx-none", None, config=config)

        assert metrics.sandbox_id == "sbx-none"
        assert metrics.cpu.percent is None
        assert metrics.memory.limit_bytes == 256 * 1024 * 1024
        assert metrics.processes.limit == 30
        assert metrics.runtime.timeout_seconds == 20.0

    def test_collect_processes_from_container(self):
        mock_container = MagicMock()
        mock_container.top.return_value = {
            "Titles": ["UID", "PID", "PPID", "C", "STIME", "TTY", "TIME", "CMD"],
            "Processes": [
                ["root", "101", "1", "0", "12:00", "?", "00:00:00", "python -m http.server"],
                ["root", "102", "1", "0", "12:01", "?", "00:00:00", "sh -c sleep 10"],
            ],
        }

        processes = MetricsCollector.collect_processes_from_container(mock_container)
        assert len(processes) == 2
        assert processes[0].pid == 101
        assert processes[0].command == "python -m http.server"
        assert processes[1].pid == 102
        assert processes[1].command == "sh -c sleep 10"

    def test_collect_processes_from_container_failure_returns_empty(self):
        mock_container = MagicMock()
        mock_container.top.side_effect = Exception("Top unsupported")

        processes = MetricsCollector.collect_processes_from_container(mock_container)
        assert processes == []
