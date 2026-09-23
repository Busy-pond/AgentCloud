"""MetricsCollector: Normalized resource telemetry extraction from Docker containers."""

import logging
from datetime import datetime, timezone
from typing import Any

from sandbox.config import SandboxConfig
from sandbox.observability.models import (
    CpuMetrics,
    MemoryMetrics,
    ProcessMetrics,
    NetworkMetrics,
    RuntimeMetrics,
    SandboxMetrics,
    ProcessInfo,
)

logger = logging.getLogger("agentcloud.sandbox.observability.metrics")


class MetricsCollector:
    """Collects and normalizes live Docker stats into standard SandboxMetrics and ProcessInfo."""

    @staticmethod
    def normalize_stats(
        sandbox_id: str,
        stats: dict[str, Any] | None,
        config: SandboxConfig | None = None,
        started_at: datetime | None = None,
    ) -> SandboxMetrics:
        """Parse a Docker stats dictionary into a normalized SandboxMetrics model.
        
        Guarantees that unavailable fields return None rather than fabricated values.
        """
        if not stats:
            return SandboxMetrics(
                sandbox_id=sandbox_id,
                timestamp=datetime.now(timezone.utc),
                cpu=CpuMetrics(limit=config.cpu_limit if config else None),
                memory=MemoryMetrics(limit_bytes=config.memory_limit_bytes if config else None),
                processes=ProcessMetrics(limit=config.pids_limit if config else None),
                network=NetworkMetrics(),
                runtime=MetricsCollector._calculate_runtime(config, started_at),
            )

        # 1. CPU Metrics
        cpu_metrics = MetricsCollector._parse_cpu(stats, config)

        # 2. Memory Metrics
        memory_metrics = MetricsCollector._parse_memory(stats, config)

        # 3. Process Metrics
        process_metrics = MetricsCollector._parse_processes(stats, config)

        # 4. Network Metrics
        network_metrics = MetricsCollector._parse_network(stats)

        # 5. Runtime Metrics
        runtime_metrics = MetricsCollector._calculate_runtime(config, started_at)

        return SandboxMetrics(
            sandbox_id=sandbox_id,
            timestamp=datetime.now(timezone.utc),
            cpu=cpu_metrics,
            memory=memory_metrics,
            processes=process_metrics,
            network=network_metrics,
            runtime=runtime_metrics,
        )

    @staticmethod
    def collect_from_container(
        sandbox_id: str,
        container: Any,
        config: SandboxConfig | None = None,
        started_at: datetime | None = None,
    ) -> SandboxMetrics:
        """Fetch stats directly from a docker-py container instance and normalize."""
        try:
            stats = container.stats(stream=False)
            return MetricsCollector.normalize_stats(
                sandbox_id=sandbox_id,
                stats=stats,
                config=config,
                started_at=started_at,
            )
        except Exception as e:
            logger.warning("Failed to collect stats from container for sandbox '%s': %s", sandbox_id, e)
            return MetricsCollector.normalize_stats(
                sandbox_id=sandbox_id,
                stats=None,
                config=config,
                started_at=started_at,
            )

    @staticmethod
    def collect_processes_from_container(container: Any) -> list[ProcessInfo]:
        """Fetch list of active processes inside the container via top().
        
        Ensures ONLY sandbox-scoped processes are returned.
        """
        if container is None:
            return []

        try:
            top_data = container.top()
            titles = [t.upper() for t in top_data.get("Titles", [])]
            processes = top_data.get("Processes", [])

            pid_idx = titles.index("PID") if "PID" in titles else 0
            cmd_idx = (
                titles.index("COMMAND")
                if "COMMAND" in titles
                else (titles.index("CMD") if "CMD" in titles else -1)
            )

            cpu_idx = titles.index("%CPU") if "%CPU" in titles else -1
            mem_idx = titles.index("%MEM") if "%MEM" in titles else -1
            stat_idx = titles.index("STAT") if "STAT" in titles else -1

            results: list[ProcessInfo] = []
            for proc_row in processes:
                if not proc_row or len(proc_row) <= pid_idx:
                    continue
                try:
                    pid_val = int(proc_row[pid_idx])
                except (ValueError, TypeError):
                    continue

                cmd_val = proc_row[cmd_idx] if 0 <= cmd_idx < len(proc_row) else "unknown"
                cpu_val = None
                if 0 <= cpu_idx < len(proc_row):
                    try:
                        cpu_val = float(proc_row[cpu_idx])
                    except (ValueError, TypeError):
                        pass

                stat_val = proc_row[stat_idx] if 0 <= stat_idx < len(proc_row) else None

                results.append(
                    ProcessInfo(
                        pid=pid_val,
                        command=str(cmd_val),
                        cpu_percent=cpu_val,
                        memory_bytes=None,
                        status=stat_val,
                    )
                )
            return results
        except Exception as e:
            logger.debug("Container top() not available or failed: %s", e)
            return []

    @staticmethod
    def _parse_cpu(stats: dict[str, Any], config: SandboxConfig | None) -> CpuMetrics:
        cpu_stats = stats.get("cpu_stats", {})
        precpu_stats = stats.get("precpu_stats", {})

        cpu_usage = cpu_stats.get("cpu_usage", {}).get("total_usage", 0)
        precpu_usage = precpu_stats.get("cpu_usage", {}).get("total_usage", 0)
        cpu_delta = cpu_usage - precpu_usage

        system_usage = cpu_stats.get("system_cpu_usage", 0)
        presystem_usage = precpu_stats.get("system_cpu_usage", 0)
        system_delta = system_usage - presystem_usage

        online_cpus = (
            cpu_stats.get("online_cpus")
            or len(cpu_stats.get("cpu_usage", {}).get("percpu_usage", []))
            or 1
        )

        cpu_percent: float | None = None
        if system_delta > 0 and cpu_delta >= 0:
            cpu_percent = round((cpu_delta / system_delta) * online_cpus * 100.0, 2)
        elif "cpu_usage" in cpu_stats and "total_usage" in cpu_stats["cpu_usage"]:
            cpu_percent = 0.0

        cpu_limit = config.cpu_limit if config else None
        return CpuMetrics(percent=cpu_percent, limit=cpu_limit)

    @staticmethod
    def _parse_memory(stats: dict[str, Any], config: SandboxConfig | None) -> MemoryMetrics:
        memory_stats = stats.get("memory_stats", {})
        if not memory_stats:
            return MemoryMetrics(
                used_bytes=None,
                limit_bytes=config.memory_limit_bytes if config else None,
                percent=None,
            )

        # Docker cgroup v1/v2 memory calculation
        used_bytes = memory_stats.get("usage")
        # Subtract inactive_file cache if available per Docker CLI convention
        stats_sub = memory_stats.get("stats", {})
        if used_bytes is not None:
            if "total_inactive_file" in stats_sub:
                used_bytes = max(0, used_bytes - stats_sub["total_inactive_file"])
            elif "inactive_file" in stats_sub:
                used_bytes = max(0, used_bytes - stats_sub["inactive_file"])

        limit_bytes = memory_stats.get("limit") or (config.memory_limit_bytes if config else None)

        mem_percent: float | None = None
        if used_bytes is not None and limit_bytes is not None and limit_bytes > 0:
            mem_percent = round((used_bytes / limit_bytes) * 100.0, 2)

        return MemoryMetrics(
            used_bytes=used_bytes,
            limit_bytes=limit_bytes,
            percent=mem_percent,
        )

    @staticmethod
    def _parse_processes(stats: dict[str, Any], config: SandboxConfig | None) -> ProcessMetrics:
        pids_stats = stats.get("pids_stats", {})
        pids_count = pids_stats.get("current") if pids_stats else None
        pids_limit = config.pids_limit if config else None
        return ProcessMetrics(count=pids_count, limit=pids_limit)

    @staticmethod
    def _parse_network(stats: dict[str, Any]) -> NetworkMetrics:
        networks = stats.get("networks")
        if not isinstance(networks, dict) or not networks:
            return NetworkMetrics(rx_bytes=None, tx_bytes=None)

        rx_total = 0
        tx_total = 0
        for net_iface in networks.values():
            if isinstance(net_iface, dict):
                rx_total += net_iface.get("rx_bytes", 0)
                tx_total += net_iface.get("tx_bytes", 0)

        return NetworkMetrics(rx_bytes=rx_total, tx_bytes=tx_total)

    @staticmethod
    def _calculate_runtime(
        config: SandboxConfig | None,
        started_at: datetime | None,
    ) -> RuntimeMetrics:
        timeout = float(config.execution_timeout_seconds) if config else None
        if started_at is None:
            return RuntimeMetrics(
                elapsed_seconds=None,
                timeout_seconds=timeout,
                remaining_seconds=timeout,
            )

        now = datetime.now(timezone.utc)
        elapsed = max(0.0, round((now - started_at).total_seconds(), 2))
        remaining = max(0.0, round(timeout - elapsed, 2)) if timeout is not None else None

        return RuntimeMetrics(
            elapsed_seconds=elapsed,
            timeout_seconds=timeout,
            remaining_seconds=remaining,
        )
