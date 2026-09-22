"""Unit tests for CleanupManager."""

import pytest
from unittest.mock import MagicMock

from sandbox.cleanup import CleanupManager
from sandbox.lifecycle import SandboxLifecycle, SandboxState
from sandbox.base import SandboxProvider


class TestCleanupManager:
    def test_idempotent_double_cleanup(self):
        manager = CleanupManager()
        sandbox_id = "sbx-idempotent-1"
        
        mock_provider = MagicMock(spec=SandboxProvider)
        lifecycle = SandboxLifecycle(sandbox_id)
        lifecycle.transition_to(SandboxState.PREPARING)
        lifecycle.transition_to(SandboxState.RUNNING)
        
        registry_cb = MagicMock()

        # First cleanup call
        res1 = manager.cleanup_sandbox(
            sandbox_id=sandbox_id,
            provider=mock_provider,
            lifecycle=lifecycle,
            registry_callback=registry_cb
        )
        assert res1 is True
        assert manager.is_cleaned(sandbox_id) is True
        assert lifecycle.current_state == SandboxState.DESTROYED
        assert lifecycle.is_terminal is True
        mock_provider.destroy.assert_called_once()
        registry_cb.assert_called_once_with(sandbox_id)

        # Second cleanup call for same sandbox_id
        res2 = manager.cleanup_sandbox(
            sandbox_id=sandbox_id,
            provider=mock_provider,
            lifecycle=lifecycle,
            registry_callback=registry_cb
        )
        assert res2 is False
        # Provider and registry should not have been called a second time
        assert mock_provider.destroy.call_count == 1
        assert registry_cb.call_count == 1

    def test_cleanup_after_mid_lifecycle_exception(self):
        manager = CleanupManager()
        sandbox_id = "sbx-mid-err"
        
        mock_provider = MagicMock(spec=SandboxProvider)
        lifecycle = SandboxLifecycle(sandbox_id)
        lifecycle.transition_to(SandboxState.PREPARING)
        
        # Simulate an exception mid-preparation
        res = manager.cleanup_sandbox(
            sandbox_id=sandbox_id,
            provider=mock_provider,
            lifecycle=lifecycle,
            failure_reason="Network creation failed"
        )
        
        assert res is True
        assert lifecycle.current_state == SandboxState.DESTROYED
        assert lifecycle.is_terminal is True
        mock_provider.destroy.assert_called_once()
        
        # Verify lifecycle history transitioned through FAILED and CLEANING to DESTROYED
        states = [h.to_state for h in lifecycle.history]
        assert SandboxState.FAILED in states
        assert SandboxState.CLEANING in states
        assert states[-1] == SandboxState.DESTROYED

    def test_cleanup_with_failing_provider_destroy(self):
        manager = CleanupManager()
        sandbox_id = "sbx-failing-destroy"
        
        mock_provider = MagicMock(spec=SandboxProvider)
        mock_provider.destroy.side_effect = RuntimeError("Underlying Docker socket error")
        
        lifecycle = SandboxLifecycle(sandbox_id)
        registry_cb = MagicMock()

        # Should swallow the provider error and still update lifecycle and registry
        res = manager.cleanup_sandbox(
            sandbox_id=sandbox_id,
            provider=mock_provider,
            lifecycle=lifecycle,
            registry_callback=registry_cb
        )
        
        assert res is True
        assert lifecycle.current_state == SandboxState.DESTROYED
        assert manager.is_cleaned(sandbox_id) is True
        registry_cb.assert_called_once_with(sandbox_id)
