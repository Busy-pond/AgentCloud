"""Typed HTTP client for the docker-tester service (the only component with Docker access)."""

from __future__ import annotations

from typing import Any, Iterator

import httpx


class DockerTesterError(RuntimeError):
    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class DockerTesterClient:
    def __init__(
        self,
        base_url: str | None,
        token: str,
        transport: httpx.BaseTransport | None = None,
        timeout: float = 120.0,
        client: httpx.Client | None = None,
    ) -> None:
        if not base_url:
            raise DockerTesterError("DOCKER_TESTER_URL is not configured")
        self.base_url = base_url.rstrip("/")
        self._client = client or httpx.Client(
            base_url=self.base_url,
            headers={"Authorization": f"Bearer {token}"} if token else {},
            timeout=httpx.Timeout(timeout, connect=10.0),
            transport=transport,
        )

    def _request(self, method: str, path: str, *, timeout: float | None = None, **kwargs: Any) -> Any:
        if timeout is not None:
            kwargs["timeout"] = httpx.Timeout(timeout, connect=10.0)
        try:
            response = self._client.request(method, path, **kwargs)
        except httpx.HTTPError as exc:
            raise DockerTesterError(f"Docker service request to {path} failed: {type(exc).__name__}") from exc
        if response.status_code >= 400:
            try:
                detail = response.json().get("detail")
            except ValueError:
                detail = None
            raise DockerTesterError(f"Docker service {method} {path} returned {response.status_code}: {detail or 'error'}", response.status_code)
        if response.headers.get("content-type", "").startswith("application/json"):
            return response.json()
        return response.text

    # -- health ----------------------------------------------------------------
    def ready(self) -> dict[str, Any]:
        return self._request("GET", "/readyz", timeout=5)

    # -- workspaces ------------------------------------------------------------
    def create_workspace(self, repo_full_name: str, clone_url: str, ref: str | None, github_token: str) -> dict[str, Any]:
        return self._request(
            "POST", "/workspaces", timeout=300,
            json={"repo_full_name": repo_full_name, "clone_url": clone_url, "ref": ref, "github_token": github_token},
        )

    def analyze(self, sandbox_id: str) -> dict[str, Any]:
        return self._request("POST", f"/workspaces/{sandbox_id}/analyze", timeout=240)

    def diff(self, sandbox_id: str) -> dict[str, Any]:
        return self._request("GET", f"/workspaces/{sandbox_id}/diff")

    def changes(self, sandbox_id: str) -> list[dict[str, Any]]:
        return self._request("GET", f"/workspaces/{sandbox_id}/changes")["changes"]

    def build(self, sandbox_id: str, deployment_id: str, commit_sha: str, context: str, dockerfile: str) -> dict[str, Any]:
        return self._request(
            "POST", f"/workspaces/{sandbox_id}/build", timeout=1800,
            json={"deployment_id": deployment_id, "commit_sha": commit_sha, "context": context, "dockerfile": dockerfile},
        )

    def delete_workspace(self, sandbox_id: str) -> dict[str, Any]:
        try:
            return self._request("DELETE", f"/workspaces/{sandbox_id}")
        except DockerTesterError as exc:
            if exc.status_code == 404:
                return {"status": "already_deleted"}
            raise

    # -- test / deploy / apps --------------------------------------------------
    def test(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/test", json=payload, timeout=600)

    def deploy(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/deploy", json=payload, timeout=300)

    def list_apps(self) -> list[dict[str, Any]]:
        return self._request("GET", "/apps")["apps"]

    def stop_app(self, slug: str) -> dict[str, Any]:
        return self._request("POST", f"/apps/{slug}/stop")

    def start_app(self, slug: str) -> dict[str, Any]:
        return self._request("POST", f"/apps/{slug}/start")

    def remove_app(self, slug: str) -> dict[str, Any]:
        return self._request("DELETE", f"/apps/{slug}")

    def app_logs(self, slug: str, tail: int = 200) -> str:
        return self._request("GET", f"/apps/{slug}/logs", params={"tail": tail})

    def stream(self, path: str, params: dict[str, Any] | None = None) -> Iterator[str]:
        """Yield raw SSE lines from a docker-tester streaming endpoint."""
        with self._client.stream("GET", path, params=params, timeout=httpx.Timeout(None, connect=10.0)) as response:
            if response.status_code >= 400:
                raise DockerTesterError(f"Stream {path} returned {response.status_code}", response.status_code)
            for line in response.iter_lines():
                yield line

    # -- observability (read-only) ---------------------------------------------
    def sandbox_get(self, sandbox_id: str, suffix: str = "", params: dict[str, Any] | None = None) -> Any:
        return self._request("GET", f"/sandboxes/{sandbox_id}{suffix}", params=params)

    def server_metrics(self, history: bool = True, limit: int = 60) -> dict[str, Any]:
        return self._request("GET", "/metrics/server", params={"history": str(history).lower(), "limit": limit})

    def component_processes(self, name: str) -> dict[str, Any]:
        return self._request("GET", f"/metrics/components/{name}/processes")
