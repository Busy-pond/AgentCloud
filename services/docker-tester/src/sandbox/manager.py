"""SandboxManager: Orchestrator for sandbox lifecycle, isolation enforcement, and concurrency."""

import logging
import threading
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Callable, Generator

from sandbox.base import SandboxProvider, ExecutionResult, SandboxMetrics, SandboxLogs
from sandbox.cleanup import CleanupManager
from sandbox.config import SandboxConfig
from sandbox.docker_provider import DockerSandboxProvider
from sandbox.exceptions import (
    SandboxNotFoundError,
    MaxSandboxesExceededError,
    SandboxError,
)
from sandbox.lifecycle import SandboxLifecycle, SandboxState

logger = logging.getLogger("agentcloud.sandbox.manager")


@dataclass
class SandboxInstance:
    """Internal container bundle holding state for an active sandbox."""
    sandbox_id: str
    config: SandboxConfig
    provider: SandboxProvider
    lifecycle: SandboxLifecycle


class SandboxManager:
    """High-level coordinator managing the lifecycle and security bounds of all sandboxes.
    
    Guarantees:
    - Strict enforcement of max_concurrent_sandboxes.
    - Lifecycle state machine advancement.
    - Guaranteed cleanup on success, exceptions, and timeouts via CleanupManager.
    """

    def __init__(
        self,
        default_config: SandboxConfig | None = None,
        provider_factory: Callable[[], SandboxProvider] | None = None,
        cleanup_manager: CleanupManager | None = None,
    ) -> None:
        self._default_config = default_config or SandboxConfig()
        self._provider_factory = provider_factory or (lambda: DockerSandboxProvider())
        self._cleanup_manager = cleanup_manager or CleanupManager()
        self._lock = threading.Lock()
        self._active_sandboxes: dict[str, SandboxInstance] = {}
        self._lifecycle_history_store: dict[str, SandboxLifecycle] = {}

    @property
    def active_sandboxes_count(self) -> int:
        """Current number of active sandboxes."""
        with self._lock:
            return len(self._active_sandboxes)

    @property
    def active_sandbox_ids(self) -> list[str]:
        """List of active sandbox IDs."""
        with self._lock:
            return list(self._active_sandboxes.keys())

    def get_lifecycle(self, sandbox_id: str) -> SandboxLifecycle | None:
        """Retrieve the lifecycle state machine and audit log for a sandbox."""
        with self._lock:
            if sandbox_id in self._active_sandboxes:
                return self._active_sandboxes[sandbox_id].lifecycle
            return self._lifecycle_history_store.get(sandbox_id)

    def create_sandbox(self, config: SandboxConfig | None = None) -> str:
        """Provision a new sandbox instance enforcing concurrency and lifecycle constraints.
        
        Args:
            config: Optional SandboxConfig override (uses default_config if not provided).
            
        Returns:
            The unique sandbox_id string.
            
        Raises:
            MaxSandboxesExceededError: If active sandboxes count reaches max_concurrent_sandboxes.
            SandboxResourceError: If provisioning underlying sandbox infrastructure fails.
        """
        effective_config = config or self._default_config

        # 1. Enforce max_concurrent_sandboxes cap
        with self._lock:
            if len(self._active_sandboxes) >= effective_config.max_concurrent_sandboxes:
                raise MaxSandboxesExceededError(
                    current_count=len(self._active_sandboxes),
                    max_limit=effective_config.max_concurrent_sandboxes
                )

        provider = self._provider_factory()
        sandbox_id: str | None = None
        lifecycle: SandboxLifecycle | None = None

        try:
            # 2. Provision sandbox resources through the provider
            sandbox_id = provider.create(effective_config)
            
            # 3. Initialize state machine and advance to RUNNING
            lifecycle = SandboxLifecycle(sandbox_id)
            lifecycle.transition_to(SandboxState.PREPARING, reason="Provisioning sandbox container and network")
            lifecycle.transition_to(SandboxState.RUNNING, reason="Sandbox container active and ready")

            instance = SandboxInstance(
                sandbox_id=sandbox_id,
                config=effective_config,
                provider=provider,
                lifecycle=lifecycle
            )

            # 4. Register in active sandboxes
            with self._lock:
                self._active_sandboxes[sandbox_id] = instance
                self._lifecycle_history_store[sandbox_id] = lifecycle

            logger.info("Sandbox '%s' successfully created and active.", sandbox_id)
            return sandbox_id

        except Exception as e:
            # 5. Guaranteed cleanup on ANY creation failure
            sid = sandbox_id or provider.sandbox_id or "failed-provision"
            logger.error("Failed to create sandbox: %s. Initiating guaranteed cleanup.", e)
            self._cleanup_manager.cleanup_sandbox(
                sandbox_id=sid,
                provider=provider,
                lifecycle=lifecycle,
                failure_reason=f"Creation failed: {e}"
            )
            if lifecycle is not None:
                with self._lock:
                    self._lifecycle_history_store[sid] = lifecycle
            raise

    def execute_in_sandbox(
        self,
        sandbox_id: str,
        command: str | list[str],
        timeout_seconds: int | None = None
    ) -> ExecutionResult:
        """Execute a command inside an active sandbox.
        
        Args:
            sandbox_id: The ID of the target sandbox.
            command: Command string or arguments list.
            timeout_seconds: Optional timeout override.
            
        Returns:
            ExecutionResult containing exit code, stdout, stderr, and timed_out flag.
            
        Raises:
            SandboxNotFoundError: If the sandbox_id does not exist or has been destroyed.
            SandboxExecutionError: If command dispatch fails.
        """
        instance = self._get_active_instance(sandbox_id)
        lifecycle = instance.lifecycle

        # Ensure lifecycle state is RUNNING
        if lifecycle.current_state == SandboxState.COLLECTING:
            lifecycle.transition_to(SandboxState.RUNNING, reason="Resuming execution from collecting state")

        try:
            result = instance.provider.execute(command, timeout_seconds=timeout_seconds)
            return result
        except Exception as e:
            logger.error("Execution error in sandbox '%s': %s", sandbox_id, e)
            raise

    def collect_logs(self, sandbox_id: str) -> SandboxLogs:
        """Retrieve stdout and stderr log streams from the sandbox."""
        instance = self._get_active_instance(sandbox_id)
        lifecycle = instance.lifecycle

        # Advance to COLLECTING state
        if lifecycle.current_state == SandboxState.RUNNING:
            lifecycle.transition_to(SandboxState.COLLECTING, reason="Collecting logs")

        try:
            logs = instance.provider.collect_logs()
            return logs
        finally:
            # Return to RUNNING state so subsequent operations can proceed
            if lifecycle.current_state == SandboxState.COLLECTING:
                lifecycle.transition_to(SandboxState.RUNNING, reason="Log collection finished")

    def collect_metrics(self, sandbox_id: str) -> SandboxMetrics:
        """Collect real-time resource utilization metrics from the sandbox."""
        instance = self._get_active_instance(sandbox_id)
        lifecycle = instance.lifecycle

        if lifecycle.current_state == SandboxState.RUNNING:
            lifecycle.transition_to(SandboxState.COLLECTING, reason="Collecting metrics")

        try:
            metrics = instance.provider.collect_metrics()
            return metrics
        finally:
            if lifecycle.current_state == SandboxState.COLLECTING:
                lifecycle.transition_to(SandboxState.RUNNING, reason="Metrics collection finished")

    def upload_file(self, sandbox_id: str, source: bytes | str, destination_path: str) -> None:
        """Upload a file or payload into the sandbox workspace."""
        instance = self._get_active_instance(sandbox_id)
        instance.provider.upload_file(source, destination_path)

    def destroy_sandbox(self, sandbox_id: str) -> None:
        """Destroy an active sandbox and reclaim all resources.
        
        Idempotent: safe to call multiple times for the same sandbox_id.
        """
        with self._lock:
            instance = self._active_sandboxes.pop(sandbox_id, None)

        if instance is not None:
            self._cleanup_manager.cleanup_sandbox(
                sandbox_id=sandbox_id,
                provider=instance.provider,
                lifecycle=instance.lifecycle,
                registry_callback=lambda sid: self._unregister_sandbox(sid)
            )
        else:
            # Ensure cleanup manager marks it clean even if untracked
            self._cleanup_manager.cleanup_sandbox(sandbox_id=sandbox_id)

    def destroy_all(self) -> None:
        """Tear down all active sandboxes managed by this instance."""
        with self._lock:
            ids = list(self._active_sandboxes.keys())

        for sid in ids:
            self.destroy_sandbox(sid)

    @contextmanager
    def sandbox_session(self, config: SandboxConfig | None = None) -> Generator[str, None, None]:
        """Context manager providing a scoped sandbox session with guaranteed cleanup."""
        sandbox_id = self.create_sandbox(config)
        try:
            yield sandbox_id
        finally:
            self.destroy_sandbox(sandbox_id)

    def _get_active_instance(self, sandbox_id: str) -> SandboxInstance:
        """Retrieve active instance or raise SandboxNotFoundError."""
        with self._lock:
            instance = self._active_sandboxes.get(sandbox_id)

        if instance is None:
            raise SandboxNotFoundError(
                f"Sandbox '{sandbox_id}' not found in active registry (it may have already been destroyed)."
            )
        return instance

    def _unregister_sandbox(self, sandbox_id: str) -> None:
        """Internal callback to ensure sandbox is removed from active registry."""
        with self._lock:
            self._active_sandboxes.pop(sandbox_id, None)
