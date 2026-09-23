"""WarningEngine: Observational threshold evaluation and resource warning event emission."""

import logging
from typing import Callable, Any
from pydantic import BaseModel, ConfigDict, Field

from sandbox.observability.models import SandboxMetrics, ResourceWarningEvent

logger = logging.getLogger("agentcloud.sandbox.observability.warning")


class WarningConfig(BaseModel):
    """Configurable threshold parameters for the warning engine (no hardcoded constants)."""
    model_config = ConfigDict(extra="forbid")

    cpu_warning_percent: float = Field(
        default=85.0,
        gt=0.0,
        le=100.0,
        description="CPU percent utilization threshold to emit warning"
    )
    memory_warning_percent: float = Field(
        default=85.0,
        gt=0.0,
        le=100.0,
        description="Memory percent utilization threshold to emit warning"
    )
    process_warning_percent: float = Field(
        default=80.0,
        gt=0.0,
        le=100.0,
        description="Process/PIDs utilization percentage of limit threshold to emit warning"
    )
    timeout_warning_seconds: float = Field(
        default=5.0,
        gt=0.0,
        description="Remaining execution time in seconds below which a deadline warning is emitted"
    )


class WarningEngine:
    """Purely observational engine evaluating telemetry against thresholds.
    
    Invariants:
    - Never mutates, kills, or alters the running sandbox.
    - Only evaluates and emits ResourceWarningEvents.
    """

    def __init__(self, config: WarningConfig | None = None) -> None:
        self.config = config or WarningConfig()
        self._listeners: list[Callable[[ResourceWarningEvent], None]] = []

    def add_listener(self, callback: Callable[[ResourceWarningEvent], None]) -> None:
        """Register a callback for emitted warning events."""
        self._listeners.append(callback)

    def evaluate(self, metrics: SandboxMetrics) -> list[ResourceWarningEvent]:
        """Evaluate current metrics against thresholds and emit warnings for any crossed limits."""
        warnings: list[ResourceWarningEvent] = []

        # 1. CPU utilization check
        if metrics.cpu.percent is not None and metrics.cpu.percent >= self.config.cpu_warning_percent:
            warnings.append(
                ResourceWarningEvent(
                    sandbox_id=metrics.sandbox_id,
                    resource="cpu",
                    current=metrics.cpu.percent,
                    limit=self.config.cpu_warning_percent,
                    message=(
                        f"CPU usage at {metrics.cpu.percent}% crossed "
                        f"warning threshold of {self.config.cpu_warning_percent}%."
                    ),
                    timestamp=metrics.timestamp,
                )
            )

        # 2. Memory utilization check
        if metrics.memory.percent is not None and metrics.memory.percent >= self.config.memory_warning_percent:
            warnings.append(
                ResourceWarningEvent(
                    sandbox_id=metrics.sandbox_id,
                    resource="memory",
                    current=metrics.memory.percent,
                    limit=self.config.memory_warning_percent,
                    message=(
                        f"Memory usage at {metrics.memory.percent}% crossed "
                        f"warning threshold of {self.config.memory_warning_percent}%."
                    ),
                    timestamp=metrics.timestamp,
                )
            )

        # 3. Process capacity check
        if (
            metrics.processes.count is not None
            and metrics.processes.limit is not None
            and metrics.processes.limit > 0
        ):
            proc_pct = round((metrics.processes.count / metrics.processes.limit) * 100.0, 2)
            if proc_pct >= self.config.process_warning_percent:
                warnings.append(
                    ResourceWarningEvent(
                        sandbox_id=metrics.sandbox_id,
                        resource="processes",
                        current=proc_pct,
                        limit=self.config.process_warning_percent,
                        message=(
                            f"Process count ({metrics.processes.count}/{metrics.processes.limit}) "
                            f"at {proc_pct}% crossed warning threshold of {self.config.process_warning_percent}%."
                        ),
                        timestamp=metrics.timestamp,
                    )
                )

        # 4. Timeout deadline approach check
        if (
            metrics.runtime.remaining_seconds is not None
            and metrics.runtime.remaining_seconds <= self.config.timeout_warning_seconds
            and metrics.runtime.remaining_seconds > 0
        ):
            warnings.append(
                ResourceWarningEvent(
                    sandbox_id=metrics.sandbox_id,
                    resource="timeout",
                    current=metrics.runtime.remaining_seconds,
                    limit=self.config.timeout_warning_seconds,
                    message=(
                        f"Execution approaching deadline: {metrics.runtime.remaining_seconds}s "
                        f"remaining (threshold: {self.config.timeout_warning_seconds}s)."
                    ),
                    timestamp=metrics.timestamp,
                )
            )

        # Notify any registered listeners
        for warning in warnings:
            for listener in list(self._listeners):
                try:
                    listener(warning)
                except Exception as e:
                    logger.warning("Warning listener failed: %s", e)

        return warnings
