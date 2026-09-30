"""Custom exceptions for AgentCloud Sandbox Foundation."""

class SandboxError(Exception):
    """Base exception for all sandbox-related errors."""
    pass


class InvalidConfigError(SandboxError, ValueError):
    """Raised when sandbox configuration parameters are invalid."""
    pass


class InvalidStateTransitionError(SandboxError):
    """Raised when an illegal state machine transition is attempted."""
    def __init__(self, sandbox_id: str, from_state: str, to_state: str, message: str | None = None):
        self.sandbox_id = sandbox_id
        self.from_state = from_state
        self.to_state = to_state
        msg = message or f"Illegal state transition for sandbox '{sandbox_id}': cannot transition from '{from_state}' to '{to_state}'."
        super().__init__(msg)


class SandboxExecutionError(SandboxError):
    """Raised when command execution inside a sandbox fails unexpectedly."""
    pass


class SandboxTimeoutError(SandboxExecutionError):
    """Raised when command execution exceeds execution_timeout_seconds."""
    pass


class SandboxResourceError(SandboxError):
    """Raised when host/Docker resource provisioning or lifecycle fails."""
    pass


class SandboxNotFoundError(SandboxError):
    """Raised when operating on a non-existent or untracked sandbox."""
    pass


class MaxSandboxesExceededError(SandboxError):
    """Raised when sandbox creation exceeds max_concurrent_sandboxes cap."""
    def __init__(self, current_count: int, max_limit: int):
        self.current_count = current_count
        self.max_limit = max_limit
        super().__init__(
            f"Cannot create sandbox: concurrent sandbox limit reached ({current_count}/{max_limit})."
        )


class SandboxSecurityError(SandboxError):
    """Raised when a security policy violation is detected."""
    pass
