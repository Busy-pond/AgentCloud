"""Unit tests for HealthCollector and SecurityCollector."""

import pytest
from unittest.mock import MagicMock

from sandbox.config import SandboxConfig
from sandbox.observability.health_security_collector import HealthCollector, SecurityCollector


class TestHealthSecurityCollector:
    def test_health_collector_healthy_container(self):
        mock_container = MagicMock()
        mock_container.attrs = {
            "State": {
                "Status": "running",
                "Health": {"Status": "healthy"},
            },
            "RestartCount": 0,
        }

        health = HealthCollector.inspect_container("api", mock_container)
        assert health.service == "api"
        assert health.status == "running"
        assert health.health == "healthy"
        assert health.restart_count == 0

    def test_health_collector_unhealthy_restarting_container(self):
        mock_container = MagicMock()
        mock_container.attrs = {
            "State": {
                "Status": "restarting",
                "Health": {"Status": "unhealthy"},
            },
            "RestartCount": 3,
        }

        health = HealthCollector.inspect_container("worker", mock_container)
        assert health.service == "worker"
        assert health.status == "restarting"
        assert health.health == "unhealthy"
        assert health.restart_count == 3

    def test_health_collector_running_without_healthcheck(self):
        mock_container = MagicMock()
        mock_container.attrs = {
            "State": {
                "Status": "running",
            },
            "RestartCount": 0,
        }

        health = HealthCollector.inspect_container("main", mock_container)
        assert health.service == "main"
        assert health.status == "running"
        assert health.health == "unknown"  # Not derived from running state

    def test_security_collector_enforced_defaults(self):
        config = SandboxConfig(
            cpu_limit=1.0,
            memory_limit="512m",
            pids_limit=100,
            execution_timeout_seconds=30,
            network_policy="none",
        )

        mock_container = MagicMock()
        mock_container.attrs = {
            "HostConfig": {
                "Privileged": False,
                "NanoCpus": 1000000000,
                "Memory": 536870912,
                "PidsLimit": 100,
                "SecurityOpt": ["no-new-privileges:true"],
            },
            "Mounts": [
                {"Source": "/tmp/sandbox/sbx-123", "Destination": "/workspace", "Mode": "rw"}
            ],
        }

        sec = SecurityCollector.inspect_security_state(config, mock_container)

        assert sec.network_isolated == "enabled"
        assert sec.privileged == "disabled"
        assert sec.docker_socket_available == "unavailable"
        assert sec.resource_limits_active == "enabled"
        assert sec.filesystem_restricted == "enabled"
        assert sec.timeout_active == "enabled"

    def test_security_collector_detects_docker_sock_breach(self):
        config = SandboxConfig(network_policy="restricted_egress")
        mock_container = MagicMock()
        mock_container.attrs = {
            "HostConfig": {
                "Privileged": False,
                "NanoCpus": 1000000000,
                "Memory": 536870912,
            },
            "Mounts": [
                {"Source": "/var/run/docker.sock", "Destination": "/var/run/docker.sock"}
            ],
        }

        sec = SecurityCollector.inspect_security_state(config, mock_container)
        assert sec.docker_socket_available == "enabled"  # Detected breach
        assert sec.network_isolated == "restricted"
