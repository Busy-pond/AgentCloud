import json
import pytest
from unittest.mock import patch, MagicMock
import subprocess
import sys
from pathlib import Path

# Add backend dir to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sandbox_cloner import SandboxedRepositoryAnalyzer

@pytest.fixture
def mock_docker_run():
    with patch("sandbox_cloner.subprocess.run") as mock_run:
        yield mock_run

def test_sandboxed_analyzer_constructs_correct_docker_command(mock_docker_run):
    analyzer = SandboxedRepositoryAnalyzer(
        clone_url="https://github.com/org/repo.git",
        access_token="fake_token"
    )
    
    # Mock the return value of docker run
    mock_result = MagicMock()
    mock_result.stdout = json.dumps({"status": "ready", "issues": []})
    mock_docker_run.return_value = mock_result
    
    result = analyzer.analyze()
    
    # Verify the mock was called
    mock_docker_run.assert_called_once()
    
    # Verify the command construction
    cmd_args = mock_docker_run.call_args[0][0]
    assert cmd_args[0] == "docker"
    assert cmd_args[1] == "run"
    assert cmd_args[2] == "--rm"
    
    # Verify the shell script inside docker
    script = cmd_args[6]
    assert "https://x-access-token:fake_token@github.com/org/repo.git" in script
    assert "git clone" in script
    assert "python /opt/agentcloud/analyzer/repository_analyzer.py" in script
    
    # Verify it parsed the JSON correctly
    assert result == {"status": "ready", "issues": []}

def test_sandboxed_analyzer_handles_docker_failure(mock_docker_run):
    analyzer = SandboxedRepositoryAnalyzer(
        clone_url="https://github.com/org/repo.git",
        access_token="fake_token"
    )
    
    # Simulate a docker failure (e.g. clone failed)
    mock_docker_run.side_effect = subprocess.CalledProcessError(
        returncode=1,
        cmd=["docker"],
        stderr="fatal: Authentication failed"
    )
    
    with pytest.raises(Exception, match="Failed to analyze repository in sandbox"):
        analyzer.analyze()

def test_sandboxed_analyzer_handles_invalid_json(mock_docker_run):
    analyzer = SandboxedRepositoryAnalyzer(
        clone_url="https://github.com/org/repo.git",
        access_token="fake_token"
    )
    
    mock_result = MagicMock()
    mock_result.stdout = "This is not JSON\nSome error occurred"
    mock_docker_run.return_value = mock_result
    
    with pytest.raises(Exception, match="Failed to parse analyzer output"):
        analyzer.analyze()
