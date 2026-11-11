"""Adapters used by the deployment orchestration workflow.

Everything Docker-shaped goes through the docker-tester HTTP API; this process has no Docker
client and no socket. GitHub tokens are minted on demand from the installation ID and are
only ever sent to docker-tester for the one-shot clone.
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from typing import Any, Awaitable, Callable

# Keep this module importable when it is used directly (for example by a test
# runner), rather than only after main.py has configured Python's import path.
repo_scanner_path = Path(__file__).resolve().parents[2] / "services" / "repo-scanner"
if str(repo_scanner_path) not in sys.path:
    sys.path.insert(0, str(repo_scanner_path))

from config import settings
from deployment import Deployment
from docker_tester_client import DockerTesterClient

TokenProvider = Callable[[int], Awaitable[str]]


async def installation_token_provider(installation_id: int) -> str:
    from github_auth import get_installation_token

    return (await get_installation_token(installation_id))["token"]


class AgentCloudDeploymentServices:
    def __init__(
        self,
        client: DockerTesterClient,
        token_provider: TokenProvider = installation_token_provider,
        *,
        require_llm: bool | None = None,
    ) -> None:
        self.client = client
        self.token_provider = token_provider
        self.require_llm = settings.REQUIRE_GEMINI if require_llm is None else require_llm

    async def clone(self, deployment: Deployment) -> dict[str, Any]:
        if deployment.installation_id is None:
            raise RuntimeError("Deployment has no GitHub installation to clone with")
        token = await self.token_provider(deployment.installation_id)
        repo = deployment.repository
        return await asyncio.to_thread(
            self.client.create_workspace, repo["full_name"], repo["clone_url"], repo.get("default_branch"), token
        )

    async def scan(self, deployment: Deployment) -> dict[str, Any]:
        return await asyncio.to_thread(self.client.analyze, self._sandbox(deployment))

    async def remediate(self, deployment: Deployment, issues: list[dict[str, Any]], analysis: dict[str, Any]) -> dict[str, Any]:
        from agent.remediation_agent import RemediationOrchestrator
        from agent.sandbox_tools import SandboxTools

        sandbox_id = self._sandbox(deployment)
        tools = SandboxTools(sandbox_id, base_url=self.client.base_url, token=settings.DOCKER_TESTER_TOKEN)
        orchestrator = RemediationOrchestrator(sandbox_id, tools=tools, require_llm=self.require_llm)
        result = await asyncio.to_thread(orchestrator.remediate, issues, analysis)
        return result.model_dump(mode="json")

    async def build(self, deployment: Deployment) -> dict[str, Any]:
        target = deployment.primary_component or {}
        return await asyncio.to_thread(
            self.client.build,
            self._sandbox(deployment),
            deployment.id,
            (deployment.commit_sha or "latest")[:12],
            target.get("context", "."),
            target.get("dockerfile", "Dockerfile"),
        )

    async def test(self, deployment: Deployment, env: dict[str, str]) -> dict[str, Any]:
        target = deployment.primary_component or {}
        payload = {
            "image": (deployment.build_result or {}).get("image"),
            "deployment_id": deployment.id,
            "env": env,
            "port": target.get("port"),
            "exposed_ports": target.get("exposed_ports") or [],
            "test_command": target.get("test_command"),
        }
        return await asyncio.to_thread(self.client.test, payload)

    async def deploy(self, deployment: Deployment, env: dict[str, str]) -> dict[str, Any]:
        target = deployment.primary_component or {}
        port = (deployment.test_result or {}).get("port") or target.get("port") or 8000
        payload = {
            "image": (deployment.build_result or {}).get("image"),
            "slug": deployment.slug,
            "port": int(port),
            "deployment_id": deployment.id,
            "env": env,
        }
        if deployment.owner_key:
            payload["tenant_id"] = deployment.owner_key
        return await asyncio.to_thread(self.client.deploy, payload)

    async def cleanup(self, deployment: Deployment) -> None:
        if deployment.sandbox_id:
            await asyncio.to_thread(self.client.delete_workspace, deployment.sandbox_id)

    async def stop_app(self, deployment: Deployment) -> dict[str, Any]:
        return await asyncio.to_thread(self.client.stop_app, deployment.slug)

    async def start_app(self, deployment: Deployment) -> dict[str, Any]:
        return await asyncio.to_thread(self.client.start_app, deployment.slug)

    async def remove_app(self, deployment: Deployment) -> dict[str, Any]:
        return await asyncio.to_thread(self.client.remove_app, deployment.slug)

    @staticmethod
    def _sandbox(deployment: Deployment) -> str:
        if not deployment.sandbox_id:
            raise RuntimeError("Deployment has no workspace sandbox")
        return deployment.sandbox_id
