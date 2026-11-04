"""
sandbox_tools.py
----------------
The 9 controlled tools the AI Remediation Agent executes strictly inside the
workspace sandbox. Every call goes over HTTP to the docker-tester service
(``/workspaces/{sandbox_id}/...``), which is the only component with Docker access
and which rejects sandbox IDs it did not create.

No tool ever writes to the host filesystem of the caller. All paths are relative to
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

from dataclasses import dataclass
import logging
import os
import shlex
from typing import Any

import httpx

logger = logging.getLogger("agentcloud.agent.sandbox_tools")

WORKSPACE_PATH = "/workspace/repository"

# Binaries the agent may run. The sandbox has no network after cloning, so even these
# cannot exfiltrate anything; the allowlist keeps the agent to inspection/build tooling.
ALLOWED_BINARIES = frozenset({"ls", "cat", "grep", "find", "python", "python3", "node", "npm", "pip", "git", "pwd"})
_SHELL_METACHARS = set(";|&<>`$\n\\")
MAX_COMMAND_TIMEOUT = 120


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
    All operations execute inside the given workspace sandbox via the docker-tester API.
    """

    def __init__(
        self,
        sandbox_id: str,
        base_url: str | None = None,
        token: str | None = None,
        client: httpx.Client | None = None,
    ):
        self.sandbox_id = sandbox_id
        base_url = (base_url or os.environ.get("DOCKER_TESTER_URL") or "http://localhost:9999").rstrip("/")
        token = token if token is not None else os.environ.get("DOCKER_TESTER_TOKEN", "")
        self._client = client or httpx.Client(
            base_url=base_url,
            headers={"Authorization": f"Bearer {token}"} if token else {},
            timeout=httpx.Timeout(180.0, connect=10.0),
        )

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        url = f"/workspaces/{self.sandbox_id}{path}"
        try:
            response = self._client.request(method, url, **kwargs)
        except httpx.HTTPError as exc:
            raise SandboxToolError(f"docker-tester unreachable: {exc}") from exc
        if response.status_code >= 400:
            try:
                detail = response.json().get("detail", response.text)
            except ValueError:
                detail = response.text
            raise SandboxToolError(f"{method} {path} failed ({response.status_code}): {detail}")
        return response.json()

    def _exec(self, argv: list[str], timeout: int = 30, workdir: str | None = None) -> dict[str, Any]:
        """Run an argv (never a shell string) inside the sandbox and return the exec result."""
        logger.debug("SandboxTools._exec: %s", argv)
        body: dict[str, Any] = {"argv": argv, "timeout": timeout}
        if workdir:
            body["workdir"] = workdir
        return self._request("POST", "/exec", json=body)

    @staticmethod
    def _safe_rel(path: str) -> str:
        cleaned = (path or ".").replace("\\", "/").lstrip("/")
        if ".." in cleaned.split("/"):
            raise SandboxToolError(f"Path '{path}' must not contain '..'")
        return cleaned or "."

    # ------------------------------------------------------------------
    # Tool: list_files
    # ------------------------------------------------------------------

    def list_files(self, path: str = ".") -> list[str]:
        """List directory entries inside /workspace/repository/<path>."""
        target = f"{WORKSPACE_PATH}/{self._safe_rel(path)}".rstrip("/.").rstrip("/") or WORKSPACE_PATH
        result = self._exec(["find", target, "-maxdepth", "2", "-not", "-path", "*/.*"])
        if result["exit_code"] != 0:
            raise SandboxToolError(f"list_files failed: {result['stderr']}")
        return [
            line.replace(WORKSPACE_PATH + "/", "", 1).replace(WORKSPACE_PATH, ".")
            for line in result["stdout"].splitlines()
            if line.strip()
        ]

    # ------------------------------------------------------------------
    # Tool: read_file
    # ------------------------------------------------------------------

    def read_file(self, path: str, max_lines: int = 500) -> str:
        """Read up to max_lines lines from a file inside the sandbox."""
        data = self._request("GET", "/files", params={"path": self._safe_rel(path)})
        lines = data["content"].splitlines(keepends=True)
        return "".join(lines[: max(1, int(max_lines))])

    # ------------------------------------------------------------------
    # Tool: search_files
    # ------------------------------------------------------------------

    def search_files(self, pattern: str, file_pattern: str = "*") -> list[dict[str, Any]]:
        """Ripgrep-style search: find lines matching `pattern` in files matching `file_pattern`."""
        argv = ["grep", "-rn", f"--include={file_pattern or '*'}", "--exclude-dir=.git", "-E", "--", pattern, WORKSPACE_PATH]
        result = self._exec(argv, timeout=60)
        if result["exit_code"] not in (0, 1):  # 1 == no matches
            raise SandboxToolError(f"search_files failed: {result['stderr']}")
        matches = []
        for line in result["stdout"].splitlines()[:100]:
            # Format: /workspace/repository/path/file.py:42:matched line content
            parts = line.split(":", 2)
            if len(parts) < 3:
                continue
            try:
                line_no = int(parts[1])
            except ValueError:
                line_no = 0
            matches.append({
                "file": parts[0].replace(WORKSPACE_PATH + "/", "", 1),
                "line": line_no,
                "content": parts[2],
            })
        return matches

    # ------------------------------------------------------------------
    # Tool: write_file
    # ------------------------------------------------------------------

    def write_file(self, path: str, content: str) -> bool:
        """Create or overwrite a file inside the sandbox workspace."""
        self._request("PUT", "/files", json={"path": self._safe_rel(path), "content": content})
        logger.info("SandboxTools.write_file: wrote '%s'", path)
        return True

    # ------------------------------------------------------------------
    # Tool: modify_file
    # ------------------------------------------------------------------

    def modify_file(self, path: str, target: str, replacement: str) -> bool:
        """Replace the first occurrence of `target` string with `replacement` in a file."""
        rel = self._safe_rel(path)
        current = self._request("GET", "/files", params={"path": rel})
        if current.get("truncated"):
            raise SandboxToolError(f"modify_file: '{path}' is too large to patch safely")
        if target not in current["content"]:
            raise SandboxToolError(f"modify_file: target text not found in '{path}'")
        self._request("PUT", "/files", json={"path": rel, "content": current["content"].replace(target, replacement, 1)})
        logger.info("SandboxTools.modify_file: patched '%s'", path)
        return True

    # ------------------------------------------------------------------
    # Tool: delete_file
    # ------------------------------------------------------------------

    def delete_file(self, path: str) -> bool:
        """Delete a file from the sandbox workspace."""
        self._request("DELETE", "/files", params={"path": self._safe_rel(path)})
        return True

    # ------------------------------------------------------------------
    # Tool: run_command
    # ------------------------------------------------------------------

    def run_command(self, command: str, timeout: int = 60) -> dict[str, Any]:
        """
        Execute an allowlisted command (no shell operators) in the repository directory.
        Returns {returncode, stdout, stderr}.
        """
        if any(ch in _SHELL_METACHARS for ch in command):
            raise SandboxToolError("Shell operators (; | & < > ` $ \\) are not allowed; run one command at a time")
        try:
            argv = shlex.split(command)
        except ValueError as exc:
            raise SandboxToolError(f"Could not parse command: {exc}") from exc
        if not argv:
            raise SandboxToolError("Empty command")
        binary = argv[0].rsplit("/", 1)[-1]
        if binary not in ALLOWED_BINARIES:
            raise SandboxToolError(f"'{binary}' is not allowed. Allowed: {', '.join(sorted(ALLOWED_BINARIES))}")
        result = self._exec(argv, timeout=max(1, min(int(timeout), MAX_COMMAND_TIMEOUT)), workdir=WORKSPACE_PATH)
        return {
            "returncode": result["exit_code"],
            "stdout": result["stdout"][:4000],   # cap for LLM context
            "stderr": result["stderr"][:2000],
        }

    # ------------------------------------------------------------------
    # Tool: git_diff
    # ------------------------------------------------------------------

    def git_diff(self) -> str:
        """Return the unified diff of all changes (including new files) in the workspace."""
        data = self._request("GET", "/diff")
        return data.get("diff", "") + "\n\n--- git status ---\n" + data.get("status", "")

    # ------------------------------------------------------------------
    # Tool: run_analyzer
    # ------------------------------------------------------------------

    def run_analyzer(self) -> dict[str, Any]:
        """
        Re-run the deterministic RepositoryAnalyzer inside the sandbox to get
        an updated readiness assessment after agent modifications.
        """
        return self._request("POST", "/analyze")
