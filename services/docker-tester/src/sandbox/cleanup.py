"""CleanupManager: Idempotent teardown and lifecycle bookkeeping for sandboxes."""

import logging
import threading
from typing import Callable

from sandbox.base import SandboxProvider
from sandbox.lifecycle import SandboxLifecycle, SandboxState

logger = logging.getLogger("agentcloud.sandbox.cleanup")


class CleanupManager:
    """Orchestrates safe, idempotent resource teardown and manager bookkeeping.
    
    Guarantees that `destroy()` and lifecycle transitions to DESTROYED are executed
    exactly once per sandbox, even under concurrent or repeated cleanup requests.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._cleaned_sandboxes: set[str] = set()

    def is_cleaned(self, sandbox_id: str) -> bool:
        """Check whether a sandbox has already completed cleanup."""
        with self._lock:
            return sandbox_id in self._cleaned_sandboxes

    def cleanup_sandbox(
        self,
        sandbox_id: str,
        provider: SandboxProvider | None = None,
        lifecycle: SandboxLifecycle | None = None,
        registry_callback: Callable[[str], None] | None = None,
        failure_reason: str | None = None,
    ) -> bool:
        """Clean up all resources associated with a sandbox.
        
        Args:
            sandbox_id: The unique identifier of the sandbox.
            provider: The SandboxProvider instance responsible for the sandbox (optional).
            lifecycle: The SandboxLifecycle state machine tracking the sandbox (optional).
            registry_callback: Callback invoked to unregister the sandbox from active registries.
            failure_reason: Optional reason if cleanup is running due to an error.
            
        Returns:
            True if cleanup was performed; False if the sandbox was already cleaned.
        """
        with self._lock:
            if sandbox_id in self._cleaned_sandboxes:
                logger.debug("Sandbox '%s' has already been cleaned up. Skipping.", sandbox_id)
                return False

            # Mark as cleaned before executing to ensure idempotency even under concurrency
            self._cleaned_sandboxes.add(sandbox_id)

        # 1. Update lifecycle state to CLEANING if not already terminal
        if lifecycle is not None and not lifecycle.is_terminal:
            try:
                current = lifecycle.current_state
                if current in (SandboxState.CREATED, SandboxState.PREPARING):
                    # Early termination before running goes through FAILED -> CLEANING
                    lifecycle.transition_to(SandboxState.FAILED, reason=failure_reason or "Early termination before running")
                    lifecycle.transition_to(SandboxState.CLEANING, reason="Cleanup initiated")
                elif current in (SandboxState.RUNNING, SandboxState.COLLECTING):
                    if failure_reason:
                        lifecycle.transition_to(SandboxState.FAILED, reason=failure_reason)
                        lifecycle.transition_to(SandboxState.CLEANING, reason="Cleanup initiated after failure")
                    else:
                        lifecycle.transition_to(SandboxState.CLEANING, reason="Cleanup initiated")
                elif current == SandboxState.FAILED:
                    lifecycle.transition_to(SandboxState.CLEANING, reason="Cleanup initiated after failure")
            except Exception as e:
                logger.warning("Failed to advance lifecycle state to CLEANING for sandbox '%s': %s", sandbox_id, e)

        # 2. Teardown underlying provider resources
        if provider is not None:
            try:
                provider.destroy()
            except Exception as e:
                logger.error("Error destroying provider resources for sandbox '%s': %s", sandbox_id, e)

        # 3. Finalize lifecycle state to DESTROYED
        if lifecycle is not None and not lifecycle.is_terminal:
            try:
                if lifecycle.current_state == SandboxState.CLEANING:
                    lifecycle.transition_to(SandboxState.DESTROYED, reason="Cleanup complete")
                else:
                    # If still not in CLEANING, force transition through valid route
                    if lifecycle.current_state in (SandboxState.CREATED, SandboxState.PREPARING):
                        lifecycle.transition_to(SandboxState.FAILED, reason="Forced failure")
                    if lifecycle.current_state == SandboxState.FAILED:
                        lifecycle.transition_to(SandboxState.CLEANING, reason="Forced cleaning")
                    if lifecycle.current_state == SandboxState.CLEANING:
                        lifecycle.transition_to(SandboxState.DESTROYED, reason="Cleanup complete")
            except Exception as e:
                logger.warning("Failed to advance lifecycle state to DESTROYED for sandbox '%s': %s", sandbox_id, e)

        # 4. Invoke unregistration callback
        if registry_callback is not None:
            try:
                registry_callback(sandbox_id)
            except Exception as e:
                logger.warning("Registry unregister callback failed for sandbox '%s': %s", sandbox_id, e)

        return True
