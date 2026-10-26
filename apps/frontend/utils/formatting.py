"""Formatting helpers for durations, bytes, timestamps, and numbers."""

import time
from datetime import datetime

def format_duration(seconds: float | int | None) -> str:
    """Format duration in seconds to human readable format."""
    if seconds is None:
        return "0.0s"
    if seconds < 1:
        return f"{int(seconds * 1000)} ms"
    if seconds < 60:
        return f"{seconds:.1f} sec"
    minutes = int(seconds // 60)
    rem_sec = seconds % 60
    return f"{minutes}m {rem_sec:.0f}s"

def format_bytes(bytes_num: int | float | None) -> str:
    """Format bytes into MB, GB etc."""
    if not bytes_num:
        return "0 B"
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if abs(bytes_num) < 1024.0:
            return f"{bytes_num:.1f} {unit}"
        bytes_num /= 1024.0
    return f"{bytes_num:.1f} PB"

def format_timestamp(ts: float | str | None = None) -> str:
    """Format timestamp to HH:MM:SS or string."""
    if ts is None:
        ts = time.time()
    if isinstance(ts, (int, float)):
        return datetime.fromtimestamp(ts).strftime("%H:%M:%S")
    return str(ts)
