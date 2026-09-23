"""Unit tests for LogCollector."""

import pytest
from datetime import datetime, timezone
from unittest.mock import MagicMock

from sandbox.observability.log_collector import LogCollector


class TestLogCollector:
    @pytest.mark.parametrize("line,expected_level", [
        ("2026-09-23T06:30:00.123456Z [INFO] Application started on port 8000", "INFO"),
        ("INFO: Uvicorn running on http://127.0.0.1:8000", "INFO"),
        ("2026-09-23T06:30:01Z WARN: High memory utilization detected", "WARN"),
        ("WARNING: Disk space below 10%", "WARN"),
        ("ERROR: Connection refused to database", "ERROR"),
        ("Traceback (most recent call last):", "ERROR"),
        ("FATAL: Out of memory killer invoked", "CRITICAL"),
        ("CRITICAL: Unhandled kernel panic", "CRITICAL"),
        ("DEBUG: Entering internal handler function", "DEBUG"),
        ("Running step 1 of 4 in pipeline", "UNKNOWN"),
        ("Plain output line with no level tags", "UNKNOWN"),
    ])
    def test_detect_log_level(self, line, expected_level):
        assert LogCollector.detect_log_level(line) == expected_level

    def test_parse_log_line_with_docker_timestamp(self):
        raw = "2026-09-23T10:15:30.500000Z [ERROR] Failed to bind address"
        event = LogCollector.parse_log_line("sbx-log", raw, stream="stdout", service="api")

        assert event.sandbox_id == "sbx-log"
        assert event.service == "api"
        assert event.stream == "stdout"
        assert event.level == "ERROR"
        assert event.message == "[ERROR] Failed to bind address"
        assert event.timestamp.year == 2026
        assert event.timestamp.minute == 15
        assert event.timestamp.second == 30

    def test_parse_log_line_unstructured_without_timestamp(self):
        raw = "Just a plain message"
        event = LogCollector.parse_log_line("sbx-log", raw, stream="stdout")

        assert event.sandbox_id == "sbx-log"
        assert event.stream == "stdout"
        assert event.level == "UNKNOWN"
        assert event.message == "Just a plain message"
        assert isinstance(event.timestamp, datetime)

    def test_collect_from_container(self):
        mock_container = MagicMock()
        mock_container.logs.side_effect = lambda stdout, stderr, timestamps, tail: (
            b"2026-09-23T10:00:01Z [INFO] Started\n2026-09-23T10:00:03Z [INFO] Processing\n"
            if stdout else
            b"2026-09-23T10:00:02Z [WARN] Retrying connection\n"
        )

        events = LogCollector.collect_from_container("sbx-cont", mock_container)
        assert len(events) == 3
        # Merged and sorted chronologically
        assert events[0].timestamp < events[1].timestamp < events[2].timestamp
        assert events[0].level == "INFO"
        assert events[1].level == "WARN"
        assert events[2].level == "INFO"
