"""Deployment workflow coordination and state management.

The orchestration logic is deliberately independent from FastAPI so it runs the same way
inside the Celery worker and in tests. The pipeline is resumable: it stops at
AWAITING_APPROVAL / AWAITING_SECRETS and ``run()`` continues from CONFIGURATION_READY once
the user has acted.

    REPOSITORIES_UPLOADED → CLONING → SCANNING → CONFIGURATION_READY
      → (blocking agent_allowed issues) REMEDIATING → AWAITING_APPROVAL → (approve) CONFIGURATION_READY
      → (missing secrets) AWAITING_SECRETS → (submit) CONFIGURATION_READY
      → BUILDING → TESTING → PASSED | FAILED
      → DEPLOYING → RUNNING → STOPPED
    any non-terminal → ERROR
"""

from __future__ import annotations

import logging
import posixpath
import re
from dataclasses import dataclass, field
from datetime import timezone, datetime
from enum import StrEnum
from threading import RLock
from typing import Any, Protocol
from uuid import uuid4

from events import publish_deployment_event
from stores import InMemoryRemediationJobStore, InMemorySecretStore, RemediationJobStore, SecretStore

logger = logging.getLogger("agentcloud.backend.deployment")


class DeploymentState(StrEnum):
    PROJECT_CREATED = "PROJECT_CREATED"
    REPOSITORIES_UPLOADED = "REPOSITORIES_UPLOADED"
    CLONING = "CLONING"
    SCANNING = "SCANNING"
    CONFIGURATION_READY = "CONFIGURATION_READY"
    REMEDIATING = "REMEDIATING"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    AWAITING_SECRETS = "AWAITING_SECRETS"
    BUILDING = "BUILDING"
    TESTING = "TESTING"
    PASSED = "PASSED"
    FAILED = "FAILED"
    DEPLOYING = "DEPLOYING"
    RUNNING = "RUNNING"
    STOPPED = "STOPPED"
    ERROR = "ERROR"


S = DeploymentState

ALLOWED_TRANSITIONS: dict[DeploymentState, set[DeploymentState]] = {
    S.PROJECT_CREATED: {S.REPOSITORIES_UPLOADED, S.ERROR},
    S.REPOSITORIES_UPLOADED: {S.CLONING, S.ERROR},
    S.CLONING: {S.SCANNING, S.ERROR},
    S.SCANNING: {S.CONFIGURATION_READY, S.ERROR},
    S.CONFIGURATION_READY: {S.REMEDIATING, S.AWAITING_SECRETS, S.BUILDING, S.ERROR},
    S.REMEDIATING: {S.AWAITING_APPROVAL, S.ERROR},
    S.AWAITING_APPROVAL: {S.CONFIGURATION_READY, S.REMEDIATING, S.ERROR},
    S.AWAITING_SECRETS: {S.CONFIGURATION_READY, S.ERROR},
    S.BUILDING: {S.TESTING, S.FAILED, S.ERROR},
    S.TESTING: {S.PASSED, S.FAILED, S.ERROR},
    S.PASSED: {S.DEPLOYING, S.ERROR},
    S.FAILED: {S.REPOSITORIES_UPLOADED},
    S.DEPLOYING: {S.RUNNING, S.ERROR},
    S.RUNNING: {S.STOPPED, S.ERROR, S.REPOSITORIES_UPLOADED},
    S.STOPPED: {S.RUNNING, S.REPOSITORIES_UPLOADED, S.ERROR},
    S.ERROR: {S.REPOSITORIES_UPLOADED},
}

# States in which a worker is actively doing something.
IN_FLIGHT_STATES = frozenset({S.REPOSITORIES_UPLOADED, S.CLONING, S.SCANNING, S.CONFIGURATION_READY, S.REMEDIATING, S.BUILDING, S.TESTING, S.PASSED, S.DEPLOYING})
WAITING_STATES = frozenset({S.AWAITING_APPROVAL, S.AWAITING_SECRETS})
# The pipeline is over; the workspace sandbox must be gone.
SETTLED_STATES = frozenset({S.RUNNING, S.STOPPED, S.FAILED, S.ERROR})
REDEPLOYABLE_STATES = frozenset({S.RUNNING, S.STOPPED, S.FAILED, S.ERROR})


class InvalidStateTransition(ValueError):
    """Raised when a caller attempts to skip or reverse a workflow stage."""


class PipelineInterrupted(RuntimeError):
    """A worker died mid-stage; the deployment is moved to ERROR so the user can redeploy."""


@dataclass
class Deployment:
    id: str
    repository: dict[str, Any]
    owner_key: str = ""
    installation_id: int | None = None
    slug: str = ""
    state: DeploymentState = DeploymentState.PROJECT_CREATED
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    error: str | None = None
    analysis: dict[str, Any] | None = None
    primary_component: dict[str, Any] | None = None
    build_result: dict[str, Any] | None = None
    test_result: dict[str, Any] | None = None
    deployment_result: dict[str, Any] | None = None
    remediation_status: str | None = None
    events: list[dict[str, Any]] = field(default_factory=list)
    sandbox_id: str | None = None
    commit_sha: str | None = None
    url: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "repository": self.repository,
            "slug": self.slug,
            "state": self.state,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "error": self.error,
            "analysis": self.analysis,
            "primary_component": self.primary_component,
            "build_result": self.build_result,
            "test_result": self.test_result,
            "deployment_result": self.deployment_result,
            "remediation_status": self.remediation_status,
            "events": self.events,
            "sandbox_id": self.sandbox_id,
            "commit_sha": self.commit_sha,
            "url": self.url,
        }


def make_slug(repository_name: str, deployment_id: str) -> str:
    base = re.sub(r"[^a-z0-9-]+", "-", (repository_name or "app").lower()).strip("-")[:30].strip("-") or "app"
    return f"{base}-{deployment_id.replace('-', '')[:6]}"


class DeploymentStore:
    """Thread-safe in-memory repository (unit tests, single-process dev).

    Production uses ``PostgresDeploymentStore`` from deployment_store_sql.py with the same interface.
    """

    def __init__(self) -> None:
        self._deployments: dict[str, Deployment] = {}
        self._lock = RLock()

    def create(self, repository: dict[str, Any], *, owner_key: str = "", installation_id: int | None = None) -> Deployment:
        deployment_id = str(uuid4())
        deployment = Deployment(
            id=deployment_id,
            repository=repository,
            owner_key=owner_key,
            installation_id=installation_id,
            slug=make_slug(repository.get("name", ""), deployment_id),
        )
        with self._lock:
            self._deployments[deployment.id] = deployment
            self.transition(deployment.id, DeploymentState.REPOSITORIES_UPLOADED)
            return deployment

    def get(self, deployment_id: str) -> Deployment | None:
        with self._lock:
            return self._deployments.get(deployment_id)

    def list_for_owner(self, owner_key: str) -> list[Deployment]:
        with self._lock:
            items = [d for d in self._deployments.values() if d.owner_key == owner_key]
        return sorted(items, key=lambda d: d.created_at, reverse=True)

    def list_by_state(self, states: set[DeploymentState]) -> list[Deployment]:
        with self._lock:
            return [d for d in self._deployments.values() if d.state in states]

    def update(self, deployment_id: str, **data: Any) -> Deployment:
        with self._lock:
            deployment = self._deployments[deployment_id]
            for key, value in data.items():
                setattr(deployment, key, value)
            deployment.updated_at = datetime.now(timezone.utc)
            return deployment

    def delete(self, deployment_id: str) -> None:
        with self._lock:
            self._deployments.pop(deployment_id, None)

    def transition(self, deployment_id: str, target: DeploymentState, *, error: str | None = None, **data: Any) -> Deployment:
        with self._lock:
            deployment = self._deployments[deployment_id]
            if target not in ALLOWED_TRANSITIONS[deployment.state]:
                raise InvalidStateTransition(f"Cannot transition {deployment.state} to {target}")
            deployment.state = target
            deployment.updated_at = datetime.now(timezone.utc)
            if target == DeploymentState.REPOSITORIES_UPLOADED:
                deployment.error = None
            if error:
                deployment.error = error
            for key, value in data.items():
                setattr(deployment, key, value)

            event_payload = {"state": target, "at": deployment.updated_at, "error": error}
            deployment.events.append(event_payload)

        # Broadcast state transition via Redis for real-time frontend updates
        publish_deployment_event(deployment_id, {
            "deployment_id": deployment_id,
            "state": target,
            "error": error,
            "timestamp": deployment.updated_at.isoformat(),
        })
        return deployment


# ---------------------------------------------------------------------------
# Build target selection
# ---------------------------------------------------------------------------

def _norm_root(path: str | None) -> str:
    path = (path or ".").replace("\\", "/").strip("/")
    return path or "."


def select_build_target(analysis: dict[str, Any]) -> dict[str, Any]:
    """Pick the one component v1 builds and deploys (monorepos: the primary component).

    Preference: a backend/frontend component with its own Dockerfile, then a root Dockerfile,
    then any Dockerfile, then the best component without one (the build reports it missing).
    """
    components = list(analysis.get("components") or [])
    order = {"backend": 0, "frontend": 1}
    components.sort(key=lambda c: (order.get(c.get("type"), 2), -(c.get("confidence") or 0)))
    dockerfiles = list((analysis.get("infrastructure") or {}).get("dockerfiles") or [])

    def by_dir(directory: str) -> dict | None:
        return next((d for d in dockerfiles if _norm_root(posixpath.dirname(d.get("path", ""))) == directory), None)

    chosen_component: dict | None = None
    chosen_dockerfile: dict | None = None
    for component in components:
        match = by_dir(_norm_root(component.get("root")))
        if match:
            chosen_component, chosen_dockerfile = component, match
            break
    if chosen_dockerfile is None:
        chosen_dockerfile = by_dir(".") or (dockerfiles[0] if dockerfiles else None)
        chosen_component = components[0] if components else None

    if chosen_dockerfile:
        context = _norm_root(posixpath.dirname(chosen_dockerfile["path"]))
        dockerfile = posixpath.basename(chosen_dockerfile["path"])
        exposed = [int(p) for p in chosen_dockerfile.get("exposed_ports") or []]
    else:
        context = _norm_root((chosen_component or {}).get("root"))
        dockerfile = "Dockerfile"
        exposed = []

    port = (chosen_component or {}).get("port") or (exposed[0] if exposed else None)
    return {
        "component_type": (chosen_component or {}).get("type"),
        "framework": (chosen_component or {}).get("framework"),
        "root": _norm_root((chosen_component or {}).get("root")),
        "context": context,
        "dockerfile": dockerfile,
        "port": port,
        "exposed_ports": exposed,
        "test_command": (chosen_component or {}).get("test_command"),
        "has_dockerfile": chosen_dockerfile is not None,
    }


def agent_fixable_blocking_issues(analysis: dict[str, Any]) -> list[dict[str, Any]]:
    issues = (analysis.get("readiness") or {}).get("issues") or []
    return [i for i in issues if i.get("deployment_blocking") and (i.get("resolution") or {}).get("agent_allowed")]


def missing_secret_keys(analysis: dict[str, Any], provided: list[str]) -> list[str]:
    missing = (analysis.get("environment") or {}).get("missing_secrets") or []
    return sorted(set(missing) - set(provided))


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------

class DeploymentServices(Protocol):
    async def clone(self, deployment: Deployment) -> dict[str, Any]: ...

    async def scan(self, deployment: Deployment) -> dict[str, Any]: ...

    async def remediate(self, deployment: Deployment, issues: list[dict[str, Any]], analysis: dict[str, Any]) -> dict[str, Any]: ...

    async def build(self, deployment: Deployment) -> dict[str, Any]: ...

    async def test(self, deployment: Deployment, env: dict[str, str]) -> dict[str, Any]: ...

    async def deploy(self, deployment: Deployment, env: dict[str, str]) -> dict[str, Any]: ...

    async def cleanup(self, deployment: Deployment) -> None: ...

    async def stop_app(self, deployment: Deployment) -> dict[str, Any]: ...

    async def start_app(self, deployment: Deployment) -> dict[str, Any]: ...

    async def remove_app(self, deployment: Deployment) -> dict[str, Any]: ...


class DeploymentOrchestrator:
    def __init__(
        self,
        store: DeploymentStore,
        services: DeploymentServices,
        *,
        secrets: SecretStore | None = None,
        remediation_jobs: RemediationJobStore | None = None,
    ) -> None:
        self.store = store
        self.services = services
        self.secrets = secrets if secrets is not None else InMemorySecretStore()
        self.remediation_jobs = remediation_jobs if remediation_jobs is not None else InMemoryRemediationJobStore()

    # -- pipeline -----------------------------------------------------------

    async def run(self, deployment_id: str) -> Deployment:
        """Advance the pipeline as far as it can go and persist the exact stage at which it stops."""
        deployment = self.store.get(deployment_id)
        if deployment is None:
            raise KeyError(deployment_id)
        try:
            if deployment.state == S.REPOSITORIES_UPLOADED:
                await self._clone_and_scan(deployment_id)
            elif deployment.state in WAITING_STATES or deployment.state in SETTLED_STATES:
                return deployment
            elif deployment.state != S.CONFIGURATION_READY:
                raise PipelineInterrupted(f"Pipeline was interrupted during {deployment.state}; redeploy to retry")
            return await self._from_configuration(deployment_id)
        except Exception as exc:
            current = self.store.get(deployment_id)
            if current and current.state not in SETTLED_STATES:
                logger.warning("pipeline error", extra={"deployment_id": deployment_id, "stage": str(current.state)})
                failed = self.store.transition(deployment_id, S.ERROR, error=str(exc))
                await self._cleanup(deployment_id)
                return failed
            raise

    async def _clone_and_scan(self, deployment_id: str) -> None:
        deployment = self.store.transition(deployment_id, S.CLONING)
        workspace = await self.services.clone(deployment)
        deployment = self.store.transition(
            deployment_id, S.SCANNING, sandbox_id=workspace.get("sandbox_id"), commit_sha=workspace.get("commit_sha")
        )
        analysis = await self.services.scan(deployment)
        self.store.transition(
            deployment_id, S.CONFIGURATION_READY, analysis=analysis, primary_component=select_build_target(analysis)
        )

    async def _from_configuration(self, deployment_id: str) -> Deployment:
        deployment = self.store.get(deployment_id)
        analysis = deployment.analysis or {}

        if deployment.remediation_status is None:
            if agent_fixable_blocking_issues(analysis):
                return await self._remediate(deployment_id)
            deployment = self.store.update(deployment_id, remediation_status="not_needed")
        elif deployment.remediation_status == "approved":
            # The agent changed files: re-analyse so build target and secrets reflect them.
            analysis = await self.services.scan(deployment)
            deployment = self.store.update(
                deployment_id,
                analysis=analysis,
                primary_component=select_build_target(analysis),
                remediation_status="applied",
            )

        missing = missing_secret_keys(analysis, self.secrets.keys(deployment_id))
        if missing:
            return self.store.transition(deployment_id, S.AWAITING_SECRETS)

        return await self._build_test_deploy(deployment_id)

    async def _remediate(self, deployment_id: str) -> Deployment:
        deployment = self.store.transition(deployment_id, S.REMEDIATING)
        analysis = deployment.analysis or {}
        issues = (analysis.get("readiness") or {}).get("issues") or []
        try:
            result = await self.services.remediate(deployment, issues, analysis)
        except Exception as exc:
            self.remediation_jobs.save(deployment_id, deployment.sandbox_id, "failed", None, str(exc))
            raise
        self.remediation_jobs.save(deployment_id, deployment.sandbox_id, result.get("status", "completed"), result, result.get("error"))
        return self.store.transition(deployment_id, S.AWAITING_APPROVAL, remediation_status="pending_approval")

    async def _build_test_deploy(self, deployment_id: str) -> Deployment:
        deployment = self.store.transition(deployment_id, S.BUILDING)
        build = await self.services.build(deployment)
        if not build.get("success"):
            reason = build.get("failure_reason") or "Image build failed"
            failed = self.store.transition(deployment_id, S.FAILED, build_result=build, error=reason)
            await self._cleanup(deployment_id)
            return failed

        deployment = self.store.transition(deployment_id, S.TESTING, build_result=build)
        env = self.secrets.get_all(deployment_id)
        test_result = await self.services.test(deployment, env)
        if not test_result.get("passed", False):
            reason = test_result.get("failure_reason") or test_result.get("error") or "Docker test service reported a failed test run"
            failed = self.store.transition(deployment_id, S.FAILED, test_result=test_result, error=reason)
            await self._cleanup(deployment_id)
            return failed
        self.store.transition(deployment_id, S.PASSED, test_result=test_result)

        deployment = self.store.transition(deployment_id, S.DEPLOYING)
        deployment_result = await self.services.deploy(deployment, env)
        running = self.store.transition(
            deployment_id, S.RUNNING, deployment_result=deployment_result, url=deployment_result.get("url")
        )
        await self._cleanup(deployment_id)
        return running

    async def _cleanup(self, deployment_id: str) -> None:
        """Destroy the workspace sandbox; never let a cleanup failure mask the real outcome."""
        deployment = self.store.get(deployment_id)
        if not deployment or not deployment.sandbox_id:
            return
        try:
            await self.services.cleanup(deployment)
        except Exception as exc:
            logger.warning("workspace cleanup failed", extra={"deployment_id": deployment_id, "error": str(exc)})
            return
        self.store.update(deployment_id, sandbox_id=None)

    # -- user actions ---------------------------------------------------------

    def approve(self, deployment_id: str) -> Deployment:
        self._require_state(deployment_id, {S.AWAITING_APPROVAL})
        return self.store.transition(deployment_id, S.CONFIGURATION_READY, remediation_status="approved")

    async def reject(self, deployment_id: str) -> Deployment:
        self._require_state(deployment_id, {S.AWAITING_APPROVAL})
        rejected = self.store.transition(
            deployment_id, S.ERROR, error="Remediation rejected by user", remediation_status="rejected"
        )
        await self._cleanup(deployment_id)
        return rejected

    def request_remediation_rerun(self, deployment_id: str) -> Deployment:
        self._require_state(deployment_id, {S.AWAITING_APPROVAL})
        return self.store.transition(deployment_id, S.CONFIGURATION_READY, remediation_status=None)

    def secrets_submitted(self, deployment_id: str) -> Deployment:
        """Resume the pipeline once every missing secret has a value."""
        deployment = self.store.get(deployment_id)
        if deployment and deployment.state == S.AWAITING_SECRETS:
            if not missing_secret_keys(deployment.analysis or {}, self.secrets.keys(deployment_id)):
                return self.store.transition(deployment_id, S.CONFIGURATION_READY)
        return deployment

    async def stop(self, deployment_id: str) -> Deployment:
        deployment = self._require_state(deployment_id, {S.RUNNING})
        await self.services.stop_app(deployment)
        return self.store.transition(deployment_id, S.STOPPED)

    async def start(self, deployment_id: str) -> Deployment:
        deployment = self._require_state(deployment_id, {S.STOPPED})
        await self.services.start_app(deployment)
        return self.store.transition(deployment_id, S.RUNNING)

    async def prepare_redeploy(self, deployment_id: str) -> Deployment:
        """Reset to REPOSITORIES_UPLOADED; the next ``run`` clones the latest commit."""
        self._require_state(deployment_id, set(REDEPLOYABLE_STATES))
        await self._cleanup(deployment_id)
        return self.store.transition(
            deployment_id,
            S.REPOSITORIES_UPLOADED,
            analysis=None,
            primary_component=None,
            build_result=None,
            test_result=None,
            remediation_status=None,
            sandbox_id=None,
            commit_sha=None,
        )

    async def destroy(self, deployment_id: str) -> None:
        deployment = self.store.get(deployment_id)
        if deployment is None:
            return
        await self._cleanup(deployment_id)
        await self.services.remove_app(deployment)
        self.secrets.delete_all(deployment_id)
        delete_jobs = getattr(self.remediation_jobs, "delete_for", None)
        if delete_jobs:
            delete_jobs(deployment_id)
        self.store.delete(deployment_id)

    def _require_state(self, deployment_id: str, allowed: set[DeploymentState]) -> Deployment:
        deployment = self.store.get(deployment_id)
        if deployment is None:
            raise KeyError(deployment_id)
        if deployment.state not in allowed:
            raise InvalidStateTransition(
                f"Deployment is {deployment.state}; this action needs one of {sorted(str(s) for s in allowed)}"
            )
        return deployment
