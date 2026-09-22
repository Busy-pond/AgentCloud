"""Unit tests for SandboxConfig."""

import pytest
from pydantic import ValidationError
from sandbox.config import SandboxConfig, parse_memory_to_bytes


class TestSandboxConfig:
    def test_default_config_is_valid(self):
        config = SandboxConfig()
        assert config.cpu_limit == 1.0
        assert config.memory_limit == "512m"
        assert config.pids_limit == 100
        assert config.execution_timeout_seconds == 30
        assert config.network_policy == "restricted_egress"
        assert config.max_concurrent_sandboxes == 5
        assert config.base_image == "python:3.11-slim"
        assert config.allow_privileged is False
        assert config.nano_cpus == 1_000_000_000
        assert config.memory_limit_bytes == 512 * 1024 * 1024
        assert config.memory_limit_str == "512m"

    def test_custom_valid_config(self):
        config = SandboxConfig(
            cpu_limit=0.5,
            memory_limit="256m",
            pids_limit=50,
            execution_timeout_seconds=15,
            network_policy="none",
            max_concurrent_sandboxes=10,
            base_image="alpine:3.19",
            workspace_root="/custom/workspace"
        )
        assert config.cpu_limit == 0.5
        assert config.nano_cpus == 500_000_000
        assert config.memory_limit_bytes == 256 * 1024 * 1024
        assert config.pids_limit == 50
        assert config.execution_timeout_seconds == 15
        assert config.network_policy == "none"
        assert config.max_concurrent_sandboxes == 10
        assert config.base_image == "alpine:3.19"
        assert config.workspace_root == "/custom/workspace"

    def test_integer_memory_limit(self):
        config = SandboxConfig(memory_limit=1073741824)  # 1GB in bytes
        assert config.memory_limit_bytes == 1073741824
        assert config.memory_limit_str == "1073741824b"

    def test_memory_units_parsing(self):
        assert parse_memory_to_bytes("1024") == 1024
        assert parse_memory_to_bytes("1024b") == 1024
        assert parse_memory_to_bytes("64k") == 64 * 1024
        assert parse_memory_to_bytes("128m") == 128 * 1024 * 1024
        assert parse_memory_to_bytes("2g") == 2 * 1024 * 1024 * 1024

    @pytest.mark.parametrize("invalid_cpu", [0.0, -1.0, -0.01])
    def test_reject_non_positive_cpu_limit(self, invalid_cpu):
        with pytest.raises(ValidationError):
            SandboxConfig(cpu_limit=invalid_cpu)

    @pytest.mark.parametrize("invalid_pids", [0, -1, -50])
    def test_reject_non_positive_pids_limit(self, invalid_pids):
        with pytest.raises(ValidationError):
            SandboxConfig(pids_limit=invalid_pids)

    @pytest.mark.parametrize("invalid_timeout", [0, -1, -10])
    def test_reject_non_positive_timeout(self, invalid_timeout):
        with pytest.raises(ValidationError):
            SandboxConfig(execution_timeout_seconds=invalid_timeout)

    @pytest.mark.parametrize("invalid_concurrency", [0, -1, -5])
    def test_reject_non_positive_concurrency(self, invalid_concurrency):
        with pytest.raises(ValidationError):
            SandboxConfig(max_concurrent_sandboxes=invalid_concurrency)

    @pytest.mark.parametrize("invalid_memory", [
        "0m", "-512m", "0", "-100", "invalid", "512mb", "100x", ""
    ])
    def test_reject_invalid_memory_format(self, invalid_memory):
        with pytest.raises(ValidationError):
            SandboxConfig(memory_limit=invalid_memory)

    def test_reject_negative_int_memory(self):
        with pytest.raises(ValidationError):
            SandboxConfig(memory_limit=-1024)

    def test_reject_invalid_network_policy(self):
        with pytest.raises(ValidationError):
            SandboxConfig(network_policy="unrestricted")

    def test_reject_privileged_container(self):
        with pytest.raises(ValidationError):
            SandboxConfig(allow_privileged=True)

    def test_immutable_frozen_config(self):
        config = SandboxConfig()
        with pytest.raises(ValidationError):
            config.cpu_limit = 2.0
