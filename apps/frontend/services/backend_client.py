"""Backend API adapter for AgentCloud FastAPI service.

The session token is sent as ``Authorization: Bearer``; it never goes into a URL.
Sandbox/remediation views are keyed by deployment ID (the backend resolves the sandbox).
"""

from typing import Any

import requests

from data.mock_data import (
    get_demo_kpis,
    get_demo_github_auth,
    get_demo_repository,
    get_demo_sandbox,
    get_demo_agent_execution,
    get_demo_testing,
    get_demo_git_ops,
    get_demo_logs,
)
from frontend_config import BACKEND_URL

DEFAULT_BACKEND_URL = BACKEND_URL


class BackendError(Exception):
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class BackendClient:
    """Client for interacting with the AgentCloud FastAPI backend service."""

    def __init__(self, base_url: str = DEFAULT_BACKEND_URL):
        self.base_url = base_url.rstrip("/")
        self.token: str | None = None

    # ------------------------------------------------------------------
    # Plumbing
    # ------------------------------------------------------------------

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"} if self.token else {}

    def request(self, method: str, path: str, timeout: float = 15, **kwargs) -> Any:
        """Authenticated call that raises BackendError with the API's message on failure."""
        try:
            res = requests.request(method, f"{self.base_url}{path}", headers=self._headers(), timeout=timeout, **kwargs)
        except requests.RequestException as exc:
            raise BackendError(f"Backend unreachable: {type(exc).__name__}") from exc
        if res.status_code >= 400:
            try:
                detail = res.json().get("detail")
            except ValueError:
                detail = res.text[:200]
            raise BackendError(str(detail or f"HTTP {res.status_code}"), res.status_code)
        if res.status_code == 204 or not res.content:
            return None
        if res.headers.get("content-type", "").startswith("application/json"):
            return res.json()
        return res.text

    # ------------------------------------------------------------------
    # Session
    # ------------------------------------------------------------------

    def health(self) -> dict[str, Any]:
        """Check if backend API is reachable and healthy."""
        try:
            res = requests.get(f"{self.base_url}/", timeout=3)
            if res.status_code == 200:
                data = res.json()
                return {"online": True, "service": data.get("service"), "status": data.get("status")}
        except Exception:
            pass
        return {"online": False, "service": "AgentCloud Backend", "status": "offline"}

    def exchange_login_code(self, login_code: str) -> dict[str, Any]:
        data = self.request("POST", "/auth/session", json={"login_code": login_code})
        self.token = data["session_token"]
        return data

    def me(self) -> dict[str, Any]:
        return self.request("GET", "/auth/me")

    def logout(self) -> None:
        try:
            self.request("POST", "/auth/logout")
        finally:
            self.token = None

    # ------------------------------------------------------------------
    # GitHub
    # ------------------------------------------------------------------

    def list_repositories(self) -> list[dict[str, Any]]:
        return self.request("GET", "/github/repositories", timeout=45)["repositories"]

    def analyze_repository(self, repository_id: int) -> dict[str, Any]:
        return self.request("POST", "/github/analyze", json={"repository_id": repository_id}, timeout=300)

    def github_status(self, session_id: str | None = None) -> dict[str, Any]:
        """Fetch GitHub App authentication status (demo data when not connected)."""
        if self.token:
            try:
                token_info = self.request("GET", "/github/token", timeout=10)
                demo = get_demo_github_auth()
                demo["expires_at"] = token_info.get("expires_at", demo["expires_at"])
                demo["status"] = "Connected"
                return demo
            except BackendError:
                pass
        return get_demo_github_auth()

    def repository(self, session_id: str | None = None) -> dict[str, Any]:
        """Header card data for the first authorized repository, or demo data."""
        if self.token:
            try:
                repos = self.list_repositories()
                if repos:
                    demo = get_demo_repository()
                    first = repos[0]
                    demo["full_name"] = first.get("full_name", demo["full_name"])
                    demo["name"] = first.get("name", demo["name"])
                    demo["default_branch"] = first.get("default_branch", demo["default_branch"])
                    return demo
            except BackendError:
                pass
        return get_demo_repository()

    # ------------------------------------------------------------------
    # Deployments
    # ------------------------------------------------------------------

    def create_deployment(self, repository_id: int) -> dict[str, Any]:
        return self.request("POST", "/deployments", json={"repository_id": repository_id}, timeout=45)

    def list_deployments(self) -> list[dict[str, Any]]:
        return self.request("GET", "/deployments")["deployments"]

    def get_deployment(self, deployment_id: str) -> dict[str, Any]:
        return self.request("GET", f"/deployments/{deployment_id}")

    def deployment_action(self, deployment_id: str, action: str) -> Any:
        """action: approve | reject | stop | start | redeploy | open-pr"""
        return self.request("POST", f"/deployments/{deployment_id}/{action}", timeout=60)

    def delete_deployment(self, deployment_id: str) -> None:
        self.request("DELETE", f"/deployments/{deployment_id}", timeout=60)

    def secret_keys(self, deployment_id: str) -> dict[str, Any]:
        return self.request("GET", f"/deployments/{deployment_id}/secrets")

    def submit_secrets(self, deployment_id: str, values: dict[str, str]) -> dict[str, Any]:
        return self.request("POST", f"/deployments/{deployment_id}/secrets", json={"values": values})

    def app_logs(self, deployment_id: str, tail: int = 200) -> str:
        return self.request("GET", f"/deployments/{deployment_id}/logs", params={"tail": tail}) or ""

    def remediation_changes(self, deployment_id: str) -> dict[str, Any]:
        return self.request("GET", f"/remediate/{deployment_id}/changes")

    def remediation_status(self, deployment_id: str) -> dict[str, Any]:
        return self.request("GET", f"/remediate/{deployment_id}/status")

    # ------------------------------------------------------------------
    # Dashboard widgets (fall back to demo data when nothing is live)
    # ------------------------------------------------------------------

    def sandbox_status(self, deployment_id: str | None = None) -> dict[str, Any]:
        """Real-time snapshot of a deployment's sandbox if available."""
        if deployment_id and self.token:
            try:
                snapshot = self.request("GET", f"/sandboxes/{deployment_id}", timeout=5)
                demo = get_demo_sandbox()
                return {
                    "sandbox_id": snapshot.get("sandbox_id"),
                    "container_id": snapshot.get("container_id", "cnt-live"),
                    "status": snapshot.get("state", "RUNNING"),
                    "cpu_limit": demo["cpu_limit"],
                    "memory_limit": demo["memory_limit"],
                    "security_features": demo["security_features"],
                    "available_tech": demo["available_tech"],
                }
            except BackendError:
                pass
        return get_demo_sandbox()

    def execution(self, deployment_id: str | None = None) -> dict[str, Any]:
        """Remediation status for a deployment, or demo data."""
        if deployment_id and self.token:
            try:
                status_data = self.remediation_status(deployment_id)
                demo = get_demo_agent_execution()
                demo["task"] = f"Remediation for deployment {deployment_id[:8]}"
                demo["test_status"] = status_data.get("status", "RUNNING")
                return demo
            except BackendError:
                pass
        return get_demo_agent_execution()

    def tests(self) -> dict[str, Any]:
        """Fetch test execution results."""
        return get_demo_testing()

    def git_status(self, deployment_id: str | None = None) -> dict[str, Any]:
        """Diff statistics of the agent's changes, or demo data."""
        if deployment_id and self.token:
            try:
                summary = self.remediation_changes(deployment_id).get("summary", {})
                demo = get_demo_git_ops()
                demo["insertions"] = summary.get("total_insertions", 0)
                demo["deletions"] = summary.get("total_deletions", 0)
                demo["files_changed_count"] = summary.get("files_modified", 0) + summary.get("files_added", 0)
                return demo
            except BackendError:
                pass
        return get_demo_git_ops()

    def metrics(self) -> dict[str, Any]:
        """Fetch aggregated KPI metrics."""
        return get_demo_kpis()

    def logs(self, deployment_id: str | None = None) -> list[dict[str, Any]]:
        """Structured sandbox logs for a deployment, or demo logs."""
        if deployment_id and self.token:
            try:
                logs_list = self.request("GET", f"/sandboxes/{deployment_id}/logs", timeout=5)
                if logs_list:
                    return [
                        {
                            "time": item.get("timestamp", ""),
                            "level": item.get("level", "INFO").upper(),
                            "service": item.get("service", "SANDBOX").upper(),
                            "msg": item.get("message", ""),
                        }
                        for item in logs_list
                    ]
            except BackendError:
                pass
        return get_demo_logs()

    def start_execution(self, session_id: str | None = None, repository_id: int | None = None) -> dict[str, Any]:
        """Start a deployment for a repository (kept for older pages)."""
        if repository_id and self.token:
            try:
                return self.create_deployment(repository_id)
            except BackendError:
                pass
        return {"id": "dep-demo-994827", "status": "QUEUED", "message": "Demo workflow started"}
