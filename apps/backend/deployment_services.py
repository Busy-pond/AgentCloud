"""Adapters used by the deployment orchestration workflow."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

# Keep this module importable when it is used directly (for example by a test
# runner), rather than only after main.py has configured Python's import path.
repo_scanner_path = Path(__file__).resolve().parents[2] / "services" / "repo-scanner"
if str(repo_scanner_path) not in sys.path:
    sys.path.insert(0, str(repo_scanner_path))

from github_clone import clone_private_repo
from workspace.manager import WorkspaceManager
from analyzer.repository_analyzer import RepositoryAnalyzer


class AgentCloudDeploymentServices:
    def __init__(self, access_token: str, docker_tester_url: str | None) -> None:
        self.access_token = access_token
        self.docker_tester_url = docker_tester_url.rstrip("/") if docker_tester_url else None

    async def scan(self, repository: dict) -> dict:
        workspace = WorkspaceManager.create_workspace()
        try:
            repo_dir = await asyncio.to_thread(
                clone_private_repo, repository["clone_url"], workspace / repository["name"], self.access_token
            )
            return (await asyncio.to_thread(RepositoryAnalyzer(repo_dir).analyze)).model_dump()
        finally:
            # The scanner produces JSON only, so its temporary checkout never leaks.
            WorkspaceManager.cleanup(workspace)

    async def test(self, repository: dict, analysis: dict) -> dict:
        if not self.docker_tester_url:
            return {"passed": False, "error": "Docker tester service is not configured"}
        return await asyncio.to_thread(self._post, "/test", {"repository": repository, "analysis": analysis})

    async def deploy(self, repository: dict, analysis: dict) -> dict:
        # The first deployment target is the Docker tester/internal runtime service.
        if not self.docker_tester_url:
            raise RuntimeError("Deployment service is not configured")
        return await asyncio.to_thread(self._post, "/deploy", {"repository": repository, "analysis": analysis})

    async def cleanup_sandbox(self, sandbox_id: str) -> dict:
        if not self.docker_tester_url:
            raise RuntimeError("Docker tester service is not configured")
        request = Request(f"{self.docker_tester_url}/sandboxes/{sandbox_id}", method="DELETE")
        try:
            return await asyncio.to_thread(self._execute_request, request, "/sandboxes/{sandbox_id}")
        except Exception as e:
            raise RuntimeError(f"Cleanup failed for sandbox {sandbox_id}: {e}")

    def _post(self, path: str, payload: dict) -> dict:
        request = Request(
            f"{self.docker_tester_url}{path}",
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        return self._execute_request(request, path)

    def _execute_request(self, request: Request, path: str) -> dict:
        try:
            with urlopen(request, timeout=120) as response:  # nosec B310 - configured internal service URL
                body = json.loads(response.read().decode() or "{}")
        except (HTTPError, URLError, TimeoutError) as exc:
            raise RuntimeError(f"Docker service request to {path} failed: {exc}") from exc
        if not isinstance(body, dict):
            raise RuntimeError(f"Docker service returned an invalid response for {path}")
        return body
