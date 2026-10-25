"""Backend API adapter for AgentCloud FastAPI service."""

import os
import requests
from typing import Any

DEFAULT_BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")


class BackendClient:
    """Client for interacting with the AgentCloud FastAPI backend service."""

    def __init__(self, base_url: str = DEFAULT_BACKEND_URL):
        self.base_url = base_url.rstrip("/")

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

    def github_status(self, session_id: str | None = None) -> dict[str, Any]:
        """Fetch GitHub App authentication status."""
        if session_id:
            try:
                res = requests.get(
                    f"{self.base_url}/github/token",
                    params={"session_id": session_id},
                    timeout=5
                )
                if res.status_code == 200:
                    token_info = res.json()
                    return {
                        "app_name": token_info.get("app_name", "AgentCloud"),
                        "status": "Connected",
                        "expires_at": token_info.get("expires_at", "Unknown")
                    }
            except Exception:
                pass
        return {}

    def repository(self, session_id: str | None = None) -> dict[str, Any]:
        """Fetch authorized repositories from backend or fallback."""
        if session_id:
            try:
                res = requests.get(
                    f"{self.base_url}/github/repositories",
                    params={"session_id": session_id},
                    timeout=5
                )
                if res.status_code == 200:
                    repos = res.json().get("repositories", [])
                    if repos:
                        first = repos[0]
                        return {
                            "full_name": first.get("full_name", ""),
                            "name": first.get("name", ""),
                            "default_branch": first.get("default_branch", "main"),
                        }
            except Exception:
                pass
        return {}

    def sandbox_status(self, sandbox_id: str | None = None) -> dict[str, Any]:
        """Fetch real-time snapshot of active sandbox if available."""
        if sandbox_id:
            try:
                res = requests.get(f"{self.base_url}/sandboxes/{sandbox_id}", timeout=5)
                if res.status_code == 200:
                    snapshot = res.json()
                    return {
                        "sandbox_id": snapshot.get("sandbox_id", sandbox_id),
                        "container_id": snapshot.get("container_id", "cnt-live"),
                        "status": snapshot.get("state", "RUNNING"),
                        "cpu_limit": "2.0 Cores",
                        "memory_limit": "2048 MB",
                        "security_features": [],
                        "available_tech": [],
                    }
            except Exception:
                pass
        return {}

    def execution(self, sandbox_id: str | None = None) -> dict[str, Any]:
        """Fetch remediation or deployment execution status."""
        if sandbox_id:
            try:
                res = requests.get(f"{self.base_url}/remediate/{sandbox_id}/status", timeout=5)
                if res.status_code == 200:
                    status_data = res.json()
                    return {
                        "task": f"Remediation job for sandbox {sandbox_id}",
                        "test_status": status_data.get("status", "RUNNING")
                    }
            except Exception:
                pass
        return {}

    def tests(self) -> dict[str, Any]:
        """Fetch test execution results."""
        return {}

    def git_status(self, sandbox_id: str | None = None) -> dict[str, Any]:
        """Fetch Git diff and push status from backend if available."""
        if sandbox_id:
            try:
                res = requests.get(f"{self.base_url}/remediate/{sandbox_id}/changes", timeout=5)
                if res.status_code == 200:
                    changes_data = res.json()
                    summary = changes_data.get("summary", {})
                    return {
                        "insertions": summary.get("total_insertions", 0),
                        "deletions": summary.get("total_deletions", 0),
                        "files_changed_count": summary.get("files_modified", 0)
                    }
            except Exception:
                pass
        return {}

    def metrics(self) -> dict[str, Any]:
        """Fetch aggregated KPI metrics."""
        return {}

    def logs(self, sandbox_id: str | None = None) -> list[dict[str, Any]]:
        """Fetch structured execution logs."""
        if sandbox_id:
            try:
                res = requests.get(f"{self.base_url}/sandboxes/{sandbox_id}/logs", timeout=5)
                if res.status_code == 200:
                    logs_list = res.json()
                    if logs_list:
                        return [
                            {
                                "time": item.get("timestamp", "10:31:00"),
                                "level": item.get("level", "INFO").upper(),
                                "service": item.get("service", "SANDBOX").upper(),
                                "msg": item.get("message", ""),
                            }
                            for item in logs_list
                        ]
            except Exception:
                pass
        return []

    def start_execution(self, session_id: str | None = None, repository_id: int | None = None) -> dict[str, Any]:
        """Trigger backend deployment/remediation workflow if available, or return demo workflow handle."""
        if session_id and repository_id:
            try:
                res = requests.post(
                    f"{self.base_url}/deployments",
                    json={"session_id": session_id, "repository_id": repository_id},
                    timeout=10
                )
                if res.status_code in (200, 202):
                    return res.json()
            except Exception:
                pass
        return {"status": "FAILED", "message": "Backend unhandled exception"}
