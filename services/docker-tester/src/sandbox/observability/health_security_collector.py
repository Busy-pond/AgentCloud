"""HealthCollector and SecurityCollector: Container runtime posture & enforced isolation checks."""

import logging
from typing import Any

from sandbox.config import SandboxConfig
from sandbox.observability.models import (
    ServiceHealth,
    SecurityState,
    SecurityControlStatus,
    ContainerStatus,
    HealthStatus,
)

logger = logging.getLogger("agentcloud.sandbox.observability.health_security")


class HealthCollector:
    """Collects per-service runtime and health check status without conflating container state with health."""

    @staticmethod
    def inspect_container(service_name: str, container: Any) -> ServiceHealth:
        """Inspect a Docker container and return normalized ServiceHealth."""
        if container is None:
            return ServiceHealth(
                service=service_name,
                status="unknown",
                health="unknown",
                restart_count=0,
            )

        try:
            # Refresh attrs if container object supports reload
            if hasattr(container, "reload"):
                try:
                    container.reload()
                except Exception:
                    pass

            attrs = getattr(container, "attrs", {})
            state = attrs.get("State", {})

            # 1. Container runtime status
            raw_status = (state.get("Status") or getattr(container, "status", "unknown")).lower()
            status: ContainerStatus = "unknown"
            if raw_status in ("running", "created"):
                status = "running"
            elif raw_status in ("exited", "dead", "stopped"):
                status = "stopped"
            elif raw_status == "restarting":
                status = "restarting"

            # 2. Health check verdict
            health_sub = state.get("Health", {})
            raw_health = (health_sub.get("Status") or "").lower()
            health: HealthStatus = "unknown"
            if raw_health == "healthy":
                health = "healthy"
            elif raw_health == "unhealthy":
                health = "unhealthy"

            # 3. Restart count
            restart_count = int(attrs.get("RestartCount", 0))

            return ServiceHealth(
                service=service_name,
                status=status,
                health=health,
                restart_count=restart_count,
            )

        except Exception as e:
            logger.warning("Failed to inspect health for service '%s': %s", service_name, e)
            return ServiceHealth(
                service=service_name,
                status="unknown",
                health="unknown",
                restart_count=0,
            )


class SecurityCollector:
    """Evaluates applied sandbox configuration and container runtime attributes to report enforced security posture."""

    @staticmethod
    def inspect_security_state(
        config: SandboxConfig | None,
        container: Any = None,
    ) -> SecurityState:
        """Examine enforced controls and return normalized SecurityState."""
        # 1. Network isolation evaluation
        network_isolated: SecurityControlStatus = "unknown"
        if config is not None:
            if config.network_policy == "none":
                network_isolated = "enabled"
            elif config.network_policy in ("restricted_egress", "controlled"):
                network_isolated = "restricted"
            else:
                network_isolated = "disabled"

        # 2. Privileged container evaluation
        privileged: SecurityControlStatus = "disabled"
        if container is not None and hasattr(container, "attrs"):
            host_cfg = container.attrs.get("HostConfig", {})
            if host_cfg.get("Privileged") is True:
                privileged = "enabled"
            else:
                privileged = "disabled"
        elif config is not None:
            privileged = "enabled" if config.allow_privileged else "disabled"

        # 3. Docker socket accessibility evaluation
        docker_socket_available: SecurityControlStatus = "unavailable"
        if container is not None and hasattr(container, "attrs"):
            mounts = container.attrs.get("Mounts", [])
            for mount in mounts:
                source = str(mount.get("Source", "")).lower()
                destination = str(mount.get("Destination", "")).lower()
                if "docker.sock" in source or "docker.sock" in destination:
                    docker_socket_available = "enabled"
                    break

        # 4. Resource limits enforcement evaluation
        resource_limits_active: SecurityControlStatus = "disabled"
        if config is not None:
            has_cpu = config.cpu_limit > 0
            has_mem = config.memory_limit_bytes > 0
            has_pids = config.pids_limit > 0
            if has_cpu and has_mem and has_pids:
                resource_limits_active = "enabled"
            elif has_cpu or has_mem or has_pids:
                resource_limits_active = "restricted"

        if container is not None and hasattr(container, "attrs"):
            host_cfg = container.attrs.get("HostConfig", {})
            nano_cpus = host_cfg.get("NanoCpus", 0)
            mem_limit = host_cfg.get("Memory", 0)
            pids_limit = host_cfg.get("PidsLimit", 0)
            if nano_cpus > 0 and mem_limit > 0 and (pids_limit is None or pids_limit > 0):
                resource_limits_active = "enabled"

        # 5. Filesystem restrictions evaluation
        filesystem_restricted: SecurityControlStatus = "restricted"
        if container is not None and hasattr(container, "attrs"):
            sec_opts = container.attrs.get("HostConfig", {}) .get("SecurityOpt", [])
            if any("no-new-privileges:true" in str(opt) for opt in sec_opts):
                filesystem_restricted = "enabled"

        # 6. Timeout active evaluation
        timeout_active: SecurityControlStatus = "disabled"
        if config is not None and config.execution_timeout_seconds > 0:
            timeout_active = "enabled"

        return SecurityState(
            network_isolated=network_isolated,
            privileged=privileged,
            docker_socket_available=docker_socket_available,
            resource_limits_active=resource_limits_active,
            filesystem_restricted=filesystem_restricted,
            timeout_active=timeout_active,
        )
