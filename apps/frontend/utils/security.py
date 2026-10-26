"""Security and credential masking utilities for AgentCloud Streamlit UI."""

def mask_token(token: str | None, prefix: str = "gh-app-") -> str:
    """Safely mask tokens or JWT strings."""
    if not token:
        return f"{prefix}••••••••"
    if len(token) <= 8:
        return f"{prefix}••••••••"
    return f"{token[:4]}••••••••{token[-4:]}"

def mask_id(identifier: str | int | None) -> str:
    """Mask numerical or string IDs."""
    if identifier is None:
        return "****0000"
    s = str(identifier)
    if len(s) <= 4:
        return f"****{s}"
    return f"****{s[-4:]}"

def sanitize_env_vars(env_dict: dict) -> dict:
    """Filter out sensitive keys from dictionary for safe UI display."""
    forbidden = {
        "PRIVATE_KEY", "SECRET", "TOKEN", "PASSWORD", "JWT",
        "KEY", "CREDENTIAL", "AUTH"
    }
    sanitized = {}
    for k, v in env_dict.items():
        if any(f in k.upper() for f in forbidden):
            sanitized[k] = "•••••••• [REDACTED]"
        else:
            sanitized[k] = v
    return sanitized
