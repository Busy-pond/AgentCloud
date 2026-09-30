"""Deployment workflow coordination and durable-in-process state management.

The orchestration logic is deliberately independent from FastAPI.  This makes
the workflow easy to run from a worker (Celery, RQ, etc.) as well as from the
API application's background task runner.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import timezone, datetime
from enum import StrEnum
from threading import RLock
from typing import Any, Protocol
from uuid import uuid4


class DeploymentState(StrEnum):
    PROJECT_CREATED = "PROJECT_CREATED"
    REPOSITORIES_UPLOADED = "REPOSITORIES_UPLOADED"
    SCANNING = "SCANNING"
    CONFIGURATION_READY = "CONFIGURATION_READY"
    TESTING = "TESTING"
    PASSED = "PASSED"
    FAILED = "FAILED"
    DEPLOYING = "DEPLOYING"
    RUNNING = "RUNNING"
    ERROR = "ERROR"


ALLOWED_TRANSITIONS: dict[DeploymentState, set[DeploymentState]] = {
    DeploymentState.PROJECT_CREATED: {DeploymentState.REPOSITORIES_UPLOADED, DeploymentState.ERROR},
    DeploymentState.REPOSITORIES_UPLOADED: {DeploymentState.SCANNING, DeploymentState.ERROR},
    DeploymentState.SCANNING: {DeploymentState.CONFIGURATION_READY, DeploymentState.ERROR},
    DeploymentState.CONFIGURATION_READY: {DeploymentState.TESTING, DeploymentState.ERROR},
    DeploymentState.TESTING: {DeploymentState.PASSED, DeploymentState.FAILED, DeploymentState.ERROR},
    DeploymentState.PASSED: {DeploymentState.DEPLOYING, DeploymentState.ERROR},
    DeploymentState.FAILED: {DeploymentState.ERROR},
    DeploymentState.DEPLOYING: {DeploymentState.RUNNING, DeploymentState.ERROR},
    DeploymentState.RUNNING: set(),
    DeploymentState.ERROR: set(),
}


class InvalidStateTransition(ValueError):
    """Raised when a caller attempts to skip or reverse a workflow stage."""


@dataclass
class Deployment:
    id: str
    repository: dict[str, Any]
    state: DeploymentState = DeploymentState.PROJECT_CREATED
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    error: str | None = None
    analysis: dict[str, Any] | None = None
    test_result: dict[str, Any] | None = None
    deployment_result: dict[str, Any] | None = None
    events: list[dict[str, Any]] = field(default_factory=list)
    sandbox_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "repository": self.repository,
            "state": self.state,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "error": self.error,
            "analysis": self.analysis,
            "test_result": self.test_result,
            "deployment_result": self.deployment_result,
            "events": self.events,
            "sandbox_id": self.sandbox_id,
        }


class DeploymentStore:
    """Thread-safe repository; replace with a PostgreSQL implementation in production."""

    def __init__(self) -> None:
        self._deployments: dict[str, Deployment] = {}
        self._lock = RLock()

    def create(self, repository: dict[str, Any]) -> Deployment:
        deployment = Deployment(id=str(uuid4()), repository=repository)
        with self._lock:
            self._deployments[deployment.id] = deployment
            self.transition(deployment.id, DeploymentState.REPOSITORIES_UPLOADED)
            return deployment

    def get(self, deployment_id: str) -> Deployment | None:
        with self._lock:
            return self._deployments.get(deployment_id)

    def transition(self, deployment_id: str, target: DeploymentState, *, error: str | None = None, **data: Any) -> Deployment:
        with self._lock:
            deployment = self._deployments[deployment_id]
            if target not in ALLOWED_TRANSITIONS[deployment.state]:
                raise InvalidStateTransition(f"Cannot transition {deployment.state} to {target}")
            deployment.state = target
            deployment.updated_at = datetime.now(timezone.utc)
            if error:
                deployment.error = error
            for key, value in data.items():
                setattr(deployment, key, value)
            
            event_payload = {"state": target, "at": deployment.updated_at, "error": error}
            deployment.events.append(event_payload)
            
            # Broadcast state transition via Redis for real-time frontend updates
            try:
                import redis
                import json
                from config import settings
                
                redis_client = redis.Redis.from_url(settings.REDIS_URL)
                message = {
                    "deployment_id": deployment_id,
                    "state": target,
                    "error": error,
                    "timestamp": deployment.updated_at.isoformat()
                }
                redis_client.publish(f"deployment_updates:{deployment_id}", json.dumps(message))
            except Exception as e:
                # Log it but don't fail the deployment if Redis publishing fails
                print(f"Warning: Failed to publish state transition to Redis: {e}")

            return deployment


class DeploymentServices(Protocol):
    async def scan(self, repository: dict[str, Any]) -> dict[str, Any]: ...

    async def test(self, repository: dict[str, Any], analysis: dict[str, Any]) -> dict[str, Any]: ...

    async def deploy(self, repository: dict[str, Any], analysis: dict[str, Any]) -> dict[str, Any]: ...


class DeploymentOrchestrator:
    def __init__(self, store: DeploymentStore, services: DeploymentServices) -> None:
        self.store = store
        self.services = services

    async def run(self, deployment_id: str) -> Deployment:
        """Run each stage once and persist the exact stage at which it fails."""
        deployment = self.store.get(deployment_id)
        if deployment is None:
            raise KeyError(deployment_id)
        try:
            self.store.transition(deployment_id, DeploymentState.SCANNING)
            analysis = await self.services.scan(deployment.repository)
            self.store.transition(deployment_id, DeploymentState.CONFIGURATION_READY, analysis=analysis)

            self.store.transition(deployment_id, DeploymentState.TESTING)
            test_result = await self.services.test(deployment.repository, analysis)
            if not test_result.get("passed", False):
                reason = test_result.get("error") or "Docker test service reported a failed test run"
                self.store.transition(deployment_id, DeploymentState.FAILED, test_result=test_result, error=reason)
                return self.store.transition(deployment_id, DeploymentState.ERROR, error=reason)
            self.store.transition(deployment_id, DeploymentState.PASSED, test_result=test_result)

            self.store.transition(deployment_id, DeploymentState.DEPLOYING)
            deployment_result = await self.services.deploy(deployment.repository, analysis)
            return self.store.transition(deployment_id, DeploymentState.RUNNING, deployment_result=deployment_result)
        except Exception as exc:
            current = self.store.get(deployment_id)
            if current and current.state not in {DeploymentState.ERROR, DeploymentState.RUNNING}:
                return self.store.transition(deployment_id, DeploymentState.ERROR, error=str(exc))
            raise
