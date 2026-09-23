"""Normalized Pydantic models for the Sandbox Observability Layer."""

from datetime import datetime, timezone
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class CpuMetrics(BaseModel):
    """CPU metrics in percentage and limit cores."""
    model_config = ConfigDict(extra="forbid")

    percent: float | None = Field(default=None, ge=0.0, description="CPU usage percentage across cores")
    limit: float | None = Field(default=None, gt=0.0, description="CPU limit in cores")


class MemoryMetrics(BaseModel):
    """Memory metrics strictly in integer bytes and utilization percentage."""
    model_config = ConfigDict(extra="forbid")

    used_bytes: int | None = Field(default=None, ge=0, description="Current memory used in bytes")
    limit_bytes: int | None = Field(default=None, ge=0, description="Configured memory limit in bytes")
    percent: float | None = Field(default=None, ge=0.0, description="Memory utilization percentage")


class ProcessMetrics(BaseModel):
    """Process and thread metrics."""
    model_config = ConfigDict(extra="forbid")

    count: int | None = Field(default=None, ge=0, description="Active PID/thread count inside sandbox")
    limit: int | None = Field(default=None, gt=0, description="Configured PIDs limit")


class NetworkMetrics(BaseModel):
    """Network metrics strictly in integer bytes."""
    model_config = ConfigDict(extra="forbid")

    rx_bytes: int | None = Field(default=None, ge=0, description="Total received network bytes")
    tx_bytes: int | None = Field(default=None, ge=0, description="Total transmitted network bytes")


class RuntimeMetrics(BaseModel):
    """Execution runtime and timeout progress."""
    model_config = ConfigDict(extra="forbid")

    elapsed_seconds: float | None = Field(default=None, ge=0.0, description="Elapsed execution time in seconds")
    timeout_seconds: float | None = Field(default=None, gt=0.0, description="Enforced execution timeout in seconds")
    remaining_seconds: float | None = Field(default=None, ge=0.0, description="Remaining time before timeout breach")


class SandboxMetrics(BaseModel):
    """Normalized snapshot of resource utilization metrics."""
    model_config = ConfigDict(extra="forbid")

    sandbox_id: str = Field(..., min_length=1, description="Identifier of the sandbox")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    cpu: CpuMetrics = Field(default_factory=CpuMetrics)
    memory: MemoryMetrics = Field(default_factory=MemoryMetrics)
    processes: ProcessMetrics = Field(default_factory=ProcessMetrics)
    network: NetworkMetrics = Field(default_factory=NetworkMetrics)
    runtime: RuntimeMetrics = Field(default_factory=RuntimeMetrics)


class ProcessInfo(BaseModel):
    """Sandbox-scoped process telemetry (never host processes)."""
    model_config = ConfigDict(extra="forbid")

    pid: int = Field(..., ge=1, description="Process identifier inside sandbox")
    command: str = Field(..., description="Process command and arguments")
    cpu_percent: float | None = Field(default=None, ge=0.0, description="Process CPU usage percentage")
    memory_bytes: int | None = Field(default=None, ge=0, description="Process memory in bytes")
    status: str | None = Field(default=None, description="Process state (e.g. running, sleeping, zombie)")


ContainerStatus = Literal["running", "stopped", "restarting", "unknown"]
HealthStatus = Literal["healthy", "unhealthy", "unknown"]


class ServiceHealth(BaseModel):
    """Per-service/container health status."""
    model_config = ConfigDict(extra="forbid")

    service: str = Field(..., min_length=1, description="Service name or container reference")
    status: ContainerStatus = Field(default="unknown", description="Container runtime state")
    health: HealthStatus = Field(default="unknown", description="Health check verdict")
    restart_count: int = Field(default=0, ge=0, description="Number of times container restarted")


SecurityControlStatus = Literal["enabled", "disabled", "restricted", "unavailable", "unknown"]


class SecurityState(BaseModel):
    """Enforced security controls and isolation bounds."""
    model_config = ConfigDict(extra="forbid")

    network_isolated: SecurityControlStatus = Field(
        default="unknown",
        description="Network isolation policy enforcement"
    )
    privileged: SecurityControlStatus = Field(
        default="disabled",
        description="Privileged execution state (disabled means unprivileged/secure)"
    )
    docker_socket_available: SecurityControlStatus = Field(
        default="unavailable",
        description="Docker socket availability (unavailable means inaccessible/secure)"
    )
    resource_limits_active: SecurityControlStatus = Field(
        default="unknown",
        description="Cgroups resource limits enforcement"
    )
    filesystem_restricted: SecurityControlStatus = Field(
        default="unknown",
        description="Workspace filesystem isolation and restriction"
    )
    timeout_active: SecurityControlStatus = Field(
        default="unknown",
        description="Execution deadline timer enforcement"
    )


StreamType = Literal["stdout", "stderr"]
LogLevel = Literal["DEBUG", "INFO", "WARN", "WARNING", "ERROR", "CRITICAL", "UNKNOWN"]


class LogEvent(BaseModel):
    """Normalized structured log line emitted by the sandbox."""
    model_config = ConfigDict(extra="forbid")

    sandbox_id: str = Field(..., min_length=1, description="Target sandbox identifier")
    service: str = Field(default="main", description="Source service or container name")
    stream: StreamType = Field(default="stdout", description="Stream source (stdout or stderr)")
    level: LogLevel = Field(default="UNKNOWN", description="Parsed log severity level")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    message: str = Field(..., description="Log message text content")


class ResourceWarningEvent(BaseModel):
    """Telemetry event emitted when a resource consumption threshold is breached."""
    model_config = ConfigDict(extra="forbid")

    sandbox_id: str = Field(..., min_length=1)
    resource: str = Field(..., description="Resource name (e.g. cpu, memory, processes, timeout)")
    current: float = Field(..., description="Current observed value")
    limit: float = Field(..., description="Configured threshold limit")
    message: str = Field(..., description="Detailed warning message")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SandboxLifecycleEvent(BaseModel):
    """Normalized lifecycle state transition event."""
    model_config = ConfigDict(extra="forbid")

    sandbox_id: str = Field(..., min_length=1)
    state: str = Field(..., min_length=1, description="Lifecycle state name")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    duration: float | None = Field(default=None, ge=0.0, description="Duration spent in preceding state in seconds")
    message: str | None = Field(default=None, description="Informational message or reason")
    error: str | None = Field(default=None, description="Error message if transition was triggered by failure")


class SnapshotRuntime(BaseModel):
    model_config = ConfigDict(extra="forbid")
    elapsed_seconds: float | None = Field(default=None, ge=0.0)
    timeout_seconds: float | None = Field(default=None, gt=0.0)
    remaining_seconds: float | None = Field(default=None, ge=0.0)


class SnapshotResources(BaseModel):
    model_config = ConfigDict(extra="forbid")
    cpu_percent: float | None = Field(default=None, ge=0.0)
    memory_percent: float | None = Field(default=None, ge=0.0)
    process_count: int | None = Field(default=None, ge=0)


class SnapshotHealth(BaseModel):
    model_config = ConfigDict(extra="forbid")
    overall: Literal["healthy", "unhealthy", "degraded", "unknown"] = "unknown"
    services: list[ServiceHealth] = Field(default_factory=list)


class SnapshotNetwork(BaseModel):
    model_config = ConfigDict(extra="forbid")
    isolated: bool | None = None
    rx_bytes: int | None = Field(default=None, ge=0)
    tx_bytes: int | None = Field(default=None, ge=0)


class SandboxSnapshot(BaseModel):
    """Comprehensive real-time status snapshot of a sandbox environment."""
    model_config = ConfigDict(extra="forbid")

    sandbox_id: str = Field(..., min_length=1)
    state: str = Field(..., min_length=1)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    started_at: datetime | None = None
    runtime: SnapshotRuntime = Field(default_factory=SnapshotRuntime)
    resources: SnapshotResources = Field(default_factory=SnapshotResources)
    health: SnapshotHealth = Field(default_factory=SnapshotHealth)
    network: SnapshotNetwork = Field(default_factory=SnapshotNetwork)
    security: SecurityState = Field(default_factory=SecurityState)
