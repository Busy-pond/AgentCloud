"""
sandbox_tools.py
----------------
The 9 controlled tools the AI Remediation Agent executes strictly inside the
sandbox container via `docker exec`. Each tool is a pure Python function that
calls docker exec and returns a structured result.

No tool ever writes to the host filesystem. All paths are relative to
/workspace/repository inside the sandbox container.

Tools
-----
  list_files    (path)                   -> list[str]
  read_file     (path, max_lines)        -> str
  search_files  (pattern, file_pattern)  -> list[dict]
  write_file    (path, content)          -> bool
  modify_file   (path, target, replacement) -> bool
  delete_file   (path)                   -> bool
  run_command   (command, timeout)       -> dict
  git_diff      ()                       -> str
  run_analyzer  ()                       -> dict
"""

from __future__ import annotations

import json
import subprocess
import logging
import sys
from pathlib import Path
from typing import Any
from dataclasses import dataclass

logger = logging.getLogger("agentcloud.agent.sandbox_tools")

WORKSPACE_PATH = "/workspace/repository"

docker_tester_src = Path(__file__).resolve().parents[2] / "docker-tester" / "src"
if str(docker_tester_src) not in sys.path:
    sys.path.insert(0, str(docker_tester_src))

from sandbox.docker_provider import DockerSandboxProvider

class SandboxToolError(Exception):
    """Raised when a sandbox tool call fails."""

@dataclass
class MockCompletedProcess:
    returncode: int
    stdout: str
    stderr: str

class SandboxTools:
    """
    Wraps all controlled sandbox tool operations.
    All operations execute inside the given Docker container (sandbox_id).
    """

    def __init__(self, sandbox_id: str):
        self.sandbox_id = sandbox_id
        self.provider = DockerSandboxProvider()
        self.provider.attach(sandbox_id)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _exec(self, command: list[str], timeout: int = 30) -> MockCompletedProcess:
        """Run a command inside the sandbox using the SandboxProvider abstraction."""
        logger.debug("SandboxTools._exec via provider: %s", " ".join(command))
        result = self.provider.execute(command, timeout_seconds=timeout)
        
        # execution abstraction returns timed_out=True natively if it exceeds bounds
        if getattr(result, "timed_out", False):
            raise SandboxToolError(f"Command timed out after {timeout}s: {' '.join(command)}")
            
        return MockCompletedProcess(
            returncode=result.exit_code,
            stdout=result.stdout,
            stderr=result.stderr
        )

    def _exec_shell(self, shell_cmd: str, timeout: int = 60) -> MockCompletedProcess:
        """Run a shell string inside the sandbox via /bin/sh -c."""
        return self._exec(["/bin/sh", "-c", shell_cmd], timeout=timeout)

    # ------------------------------------------------------------------
    # Tool: list_files
    # ------------------------------------------------------------------

    def list_files(self, path: str = ".") -> list[str]:
        """List directory entries inside /workspace/repository/<path>."""
        if path == "." or path == "":
            target = WORKSPACE_PATH
        else:
            target = f"{WORKSPACE_PATH}/{path}".rstrip("/")
            
        result = self._exec(["find", target, "-maxdepth", "2", "-not", "-path", "*/.*"])
        if result.returncode != 0:
            raise SandboxToolError(f"list_files failed: {result.stderr}")
        lines = [
            line.replace(WORKSPACE_PATH + "/", "", 1).replace(WORKSPACE_PATH, ".")
            for line in result.stdout.splitlines()
            if line.strip()
        ]
        return lines

    # ------------------------------------------------------------------
    # Tool: read_file
    # ------------------------------------------------------------------

    def read_file(self, path: str, max_lines: int = 500) -> str:
        """Read up to max_lines lines from a file inside the sandbox."""
        target = f"{WORKSPACE_PATH}/{path}"
        result = self._exec(["head", "-n", str(max_lines), target])
        if result.returncode != 0:
            raise SandboxToolError(f"read_file failed for '{path}': {result.stderr}")
        return result.stdout

    # ------------------------------------------------------------------
    # Tool: search_files
    # ------------------------------------------------------------------

    def search_files(self, pattern: str, file_pattern: str = "*") -> list[dict[str, Any]]:
        """Ripgrep-style search: find lines matching `pattern` in files matching `file_pattern`."""
        # Use grep -r with --include
        cmd = f"grep -rn --include='{file_pattern}' -E '{pattern}' {WORKSPACE_PATH} 2>/dev/null | head -100"
        result = self._exec_shell(cmd)
        matches = []
        for line in result.stdout.splitlines():
            if ":" in line:
                # Format: /workspace/repository/path/file.py:42:matched line content
                parts = line.split(":", 2)
                if len(parts) >= 3:
                    file_path = parts[0].replace(WORKSPACE_PATH + "/", "", 1)
                    try:
                        line_no = int(parts[1])
                    except ValueError:
                        line_no = 0
                    content = parts[2]
                    matches.append({
                        "file": file_path,
                        "line": line_no,
                        "content": content,
                    })
        return matches

    # ------------------------------------------------------------------
    # Tool: write_file
    # ------------------------------------------------------------------

    def write_file(self, path: str, content: str) -> bool:
        """
        Create or overwrite a file inside the sandbox workspace.
        Content is written via a heredoc-style printf to avoid shell quoting issues.
        """
        target = f"{WORKSPACE_PATH}/{path}"
        # Ensure parent directory exists
        parent_dir = "/".join(target.split("/")[:-1])
        self._exec_shell(f"mkdir -p '{parent_dir}'")

        # Write via python3 inside the sandbox to safely handle any content
        escaped = content.replace("'", "'\\''")
        write_cmd = (
            f"python3 -c \""
            f"import os; "
            f"content = '''{escaped}'''; "
            f"open('{target}', 'w').write(content)"
            f"\""
        )
        # Use a temp file approach for reliability
        result = self._exec([
            "python3", "-c",
            f"open('{target}', 'w', encoding='utf-8').write({repr(content)})"
        ])
        if result.returncode != 0:
            raise SandboxToolError(f"write_file failed for '{path}': {result.stderr}")
        logger.info("SandboxTools.write_file: wrote '%s'", path)
        return True

    # ------------------------------------------------------------------
    # Tool: modify_file
    # ------------------------------------------------------------------

    def modify_file(self, path: str, target: str, replacement: str) -> bool:
        """
        Replace the first occurrence of `target` string with `replacement` in a file.
        Uses Python inside the sandbox for reliable unicode handling.
        Fails (rather than silently writing the file back unchanged) when
        `target` does not occur in the file, so the model learns its edit
        did not apply.
        """
        abs_path = f"{WORKSPACE_PATH}/{path}"
        result = self._exec([
            "python3", "-c",
            f"import sys;p=open('{abs_path}','r',encoding='utf-8').read();"
            f"t={repr(target)};"
            f"sys.exit('target text not found in file; read_file it and copy the exact text') if t not in p else "
            f"open('{abs_path}','w',encoding='utf-8').write(p.replace(t,{repr(replacement)},1))"
        ])
        if result.returncode != 0:
            raise SandboxToolError(f"modify_file failed for '{path}': {result.stderr}")
        logger.info("SandboxTools.modify_file: patched '%s'", path)
        return True

    # ------------------------------------------------------------------
    # Tool: delete_file
    # ------------------------------------------------------------------

    def delete_file(self, path: str) -> bool:
        """Delete a file from the sandbox workspace."""
        target = f"{WORKSPACE_PATH}/{path}"
        result = self._exec(["rm", "-f", target])
        if result.returncode != 0:
            raise SandboxToolError(f"delete_file failed for '{path}': {result.stderr}")
        return True

    # ------------------------------------------------------------------
    # Tool: run_command
    # ------------------------------------------------------------------

    def run_command(self, command: str, timeout: int = 60) -> dict[str, Any]:
        """
        Execute an arbitrary shell command inside the sandbox working directory.
        Returns {returncode, stdout, stderr}.
        """
        cmd = f"cd {WORKSPACE_PATH} && {command}"
        result = self._exec_shell(cmd, timeout=timeout)
        return {
            "returncode": result.returncode,
            "stdout": result.stdout[:4000],   # cap for LLM context
            "stderr": result.stderr[:2000],
        }

    # ------------------------------------------------------------------
    # Tool: git_diff
    # ------------------------------------------------------------------

    def git_diff(self) -> str:
        """
        Return the unified diff of all changes made inside the sandbox workspace.
        Uses `git diff` + `git diff --cached` to capture both staged and unstaged.
        """
        result = self._exec_shell(
            f"cd {WORKSPACE_PATH} && git diff HEAD 2>/dev/null || git diff 2>/dev/null"
        )
        diff_output = result.stdout or ""

        # Also show untracked new files
        untracked_result = self._exec_shell(
            f"cd {WORKSPACE_PATH} && git status --porcelain 2>/dev/null"
        )
        return diff_output + "\n\n--- git status ---\n" + untracked_result.stdout

    # ------------------------------------------------------------------
    # Tool: run_analyzer
    # ------------------------------------------------------------------

    def run_analyzer(self) -> dict[str, Any]:
        """
        Re-run the deterministic RepositoryAnalyzer inside the sandbox to get
        an updated readiness assessment after agent modifications.
        """
        result = self._exec([
            "python3",
            "/opt/agentcloud/analyzer/repository_analyzer.py",
            WORKSPACE_PATH,
        ], timeout=60)
        if result.returncode != 0:
            raise SandboxToolError(f"run_analyzer failed: {result.stderr}")
        try:
            return json.loads(result.stdout)
        except json.JSONDecodeError:
            raise SandboxToolError(
                f"run_analyzer returned non-JSON output: {result.stdout[:500]}"
            )
