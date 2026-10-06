"""LogCollector: Structured log event ingestion, timestamp parsing, and severity classification."""

import re
import logging
from datetime import datetime, timezone
from typing import Any

from sandbox.observability.models import LogEvent, LogLevel, StreamType

logger = logging.getLogger("agentcloud.sandbox.observability.logs")

# RFC3339 Docker timestamp regex at start of line
_DOCKER_TIMESTAMP_REGEX = re.compile(
    r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z?)\s*(.*)$"
)

# Severity pattern matchers
_SEVERITY_PATTERNS = [
    (re.compile(r"\b(CRITICAL|FATAL|EMERGENCY|ALERT)\b", re.IGNORECASE), "CRITICAL"),
    (re.compile(r"\b(ERROR|ERR|EXCEPTION|FAILED|FAILURE|TRACEBACK)\b", re.IGNORECASE), "ERROR"),
    (re.compile(r"\b(WARN|WARNING)\b", re.IGNORECASE), "WARN"),
    (re.compile(r"\b(INFO|NOTICE)\b", re.IGNORECASE), "INFO"),
    (re.compile(r"\b(DEBUG|TRACE|VERBOSE)\b", re.IGNORECASE), "DEBUG"),
]


class LogCollector:
    """Collects and normalizes raw container log streams into structured LogEvent objects."""

    @staticmethod
    def detect_log_level(text: str) -> LogLevel:
        """Classify log severity level from text using common logging patterns.
        
        Defaults to 'UNKNOWN' if no recognized level indicator is present.
        """
        if not text:
            return "UNKNOWN"

        for pattern, level_name in _SEVERITY_PATTERNS:
            if pattern.search(text):
                return level_name  # type: ignore[return-value]

        return "UNKNOWN"

    @staticmethod
    def parse_log_line(
        sandbox_id: str,
        line: str,
        stream: StreamType = "stdout",
        service: str = "main",
        default_timestamp: datetime | None = None,
    ) -> LogEvent:
        """Parse a single raw log line into a normalized LogEvent."""
        raw_line = line.strip()
        timestamp = default_timestamp or datetime.now(timezone.utc)
        message = raw_line

        # Try extracting Docker RFC3339 timestamp prefix if present
        match = _DOCKER_TIMESTAMP_REGEX.match(raw_line)
        if match:
            ts_str, remaining_msg = match.groups()
            try:
                # Normalize 'Z' to UTC timezone
                clean_ts = ts_str.rstrip("Z")
                if len(clean_ts) > 26:
                    clean_ts = clean_ts[:26]  # Truncate nanoseconds to microsecond precision
                parsed_dt = datetime.fromisoformat(clean_ts).replace(tzinfo=timezone.utc)
                timestamp = parsed_dt
                message = remaining_msg.strip()
            except Exception:
                pass

        # Detect log level from the extracted message
        level = LogCollector.detect_log_level(message)

        # Fallback: if message is from stderr and undetectable, default to WARN or UNKNOWN
        if stream == "stderr" and level == "UNKNOWN":
            level = "WARN"

        return LogEvent(
            sandbox_id=sandbox_id,
            service=service,
            stream=stream,
            level=level,
            timestamp=timestamp,
            message=message,
        )

    @staticmethod
    def parse_log_stream(
        sandbox_id: str,
        content: str | bytes,
        stream: StreamType = "stdout",
        service: str = "main",
    ) -> list[LogEvent]:
        """Convert a multiline log string/bytes buffer into a list of LogEvents."""
        if isinstance(content, bytes):
            text = content.decode("utf-8", errors="replace")
        else:
            text = content or ""

        lines = [ln for ln in text.splitlines() if ln.strip()]
        return [
            LogCollector.parse_log_line(
                sandbox_id=sandbox_id,
                line=line,
                stream=stream,
                service=service,
            )
            for line in lines
        ]

    @staticmethod
    def collect_from_container(
        sandbox_id: str,
        container: Any,
        service: str = "main",
        tail: int | None = None,
    ) -> list[LogEvent]:
        """Fetch stdout and stderr from an active container and return chronologically merged LogEvents."""
        if container is None:
            return []

        events: list[LogEvent] = []
        try:
            # 1. Fetch stdout with timestamps
            stdout_bytes = container.logs(
                stdout=True,
                stderr=False,
                timestamps=True,
                tail=tail if tail else "all",
            ) or b""
            events.extend(LogCollector.parse_log_stream(sandbox_id, stdout_bytes, stream="stdout", service=service))

            # 2. Fetch stderr with timestamps
            stderr_bytes = container.logs(
                stdout=False,
                stderr=True,
                timestamps=True,
                tail=tail if tail else "all",
            ) or b""
            events.extend(LogCollector.parse_log_stream(sandbox_id, stderr_bytes, stream="stderr", service=service))

            # 3. Sort merged events chronologically
            events.sort(key=lambda ev: ev.timestamp)
            return events

        except Exception as e:
            logger.warning("Failed to collect logs for sandbox '%s': %s", sandbox_id, e)
            return events
