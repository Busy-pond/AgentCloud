"""deployment_db_store.py
-----------------------
PostgreSQL / SQLAlchemy implementation of the Member 4 Deployment Store.
Enforces Optimistic Concurrency Control (OCC) at the database layer with atomic
UPDATE statements checking `version == expected_version`.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

try:
    from apps.backend.deployment_state import (
        ALLOWED_TRANSITIONS,
        ConcurrencyConflictError,
        DeploymentRecord,
        DeploymentState,
        InvalidStateTransitionError,
        RemediationAttemptRecord,
    )
except ImportError:
    from deployment_state import (
        ALLOWED_TRANSITIONS,
        ConcurrencyConflictError,
        DeploymentRecord,
        DeploymentState,
        InvalidStateTransitionError,
        RemediationAttemptRecord,
    )

try:
    from apps.backend.models.deployment import Deployment, DeploymentEvent, RemediationAttempt
except ImportError:
    from models.deployment import Deployment, DeploymentEvent, RemediationAttempt


def model_to_record(model: Deployment) -> DeploymentRecord:
    """Convert a SQLAlchemy Deployment model into a domain DeploymentRecord."""
    remediation_records = [
        RemediationAttemptRecord(
            attempt_number=att.attempt_number,
            git_diff=att.git_diff,
            files_modified=att.files_modified or [],
            timestamp=att.created_at,
        )
        for att in (model.remediation_history or [])
    ]
    event_dicts = [
        {
            "state": ev.state,
            "version": ev.version,
            "event_type": ev.event_type,
            "payload": ev.payload,
            "error": ev.error,
            "timestamp": ev.created_at.isoformat() if ev.created_at else None,
        }
        for ev in (model.events or [])
    ]

    record = DeploymentRecord(
        id=str(model.id),
        repository=model.repository_info or {},
        state=DeploymentState(model.state),
        version=model.version,
        initial_commit_sha=model.initial_commit_sha,
        approved_artifact_hash=model.approved_artifact_hash,
        workspace_snapshot_uri=model.workspace_snapshot_uri,
        sandbox_id=model.sandbox_id,
        error=model.error,
        requires_manual_approval=model.requires_manual_approval,
        approved_by=model.approved_by,
        created_at=model.created_at,
        updated_at=model.updated_at,
        remediation_history=remediation_records,
        events=event_dicts,
    )
    return record


class SqlAlchemyDeploymentStore:
    """Async database-backed deployment store implementing OCC."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self,
        repository: dict[str, Any],
        initial_commit_sha: Optional[str] = None,
        project_id: Optional[uuid.UUID] = None,
        repository_id: Optional[uuid.UUID] = None,
    ) -> DeploymentRecord:
        dep_id = uuid.uuid4()
        now = datetime.now(timezone.utc)
        model = Deployment(
            id=dep_id,
            project_id=project_id,
            repository_id=repository_id,
            repository_info=repository,
            state=DeploymentState.QUEUED.value,
            version=1,
            initial_commit_sha=initial_commit_sha,
            created_at=now,
            updated_at=now,
        )
        init_event = DeploymentEvent(
            id=uuid.uuid4(),
            deployment_id=dep_id,
            state=DeploymentState.QUEUED.value,
            version=1,
            event_type="STATE_CHANGE",
            payload={"initial_commit_sha": initial_commit_sha},
            created_at=now,
        )
        self.session.add(model)
        self.session.add(init_event)
        await self.session.commit()
        await self.session.refresh(model)
        return model_to_record(model)

    async def get(self, deployment_id: str) -> Optional[DeploymentRecord]:
        try:
            dep_uuid = uuid.UUID(deployment_id)
        except ValueError:
            return None

        stmt = select(Deployment).where(Deployment.id == dep_uuid)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        if not model:
            return None
        return model_to_record(model)

    async def transition(
        self,
        deployment_id: str,
        target_state: DeploymentState,
        expected_version: int,
        error: Optional[str] = None,
        **updates_dict: Any,
    ) -> DeploymentRecord:
        try:
            dep_uuid = uuid.UUID(deployment_id)
        except ValueError:
            raise KeyError(f"Invalid deployment ID format: {deployment_id}")

        stmt = select(Deployment).where(Deployment.id == dep_uuid)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        if not model:
            raise KeyError(f"Deployment {deployment_id} not found")

        current_state = DeploymentState(model.state)
        if target_state not in ALLOWED_TRANSITIONS[current_state]:
            raise InvalidStateTransitionError(
                f"Cannot transition from {current_state} to {target_state}"
            )

        now = datetime.now(timezone.utc)
        new_version = expected_version + 1

        update_values: dict[str, Any] = {
            "state": target_state.value,
            "version": new_version,
            "updated_at": now,
        }
        if error:
            update_values["error"] = error

        for key, val in updates_dict.items():
            if hasattr(Deployment, key):
                update_values[key] = val

        # Atomic OCC update: only updates if current version matches expected_version
        update_stmt = (
            update(Deployment)
            .where(Deployment.id == dep_uuid, Deployment.version == expected_version)
            .values(**update_values)
        )
        update_result = await self.session.execute(update_stmt)

        if update_result.rowcount == 0:
            raise ConcurrencyConflictError(
                f"Version conflict for deployment {deployment_id}: expected {expected_version}"
            )

        # Log transition event
        event = DeploymentEvent(
            id=uuid.uuid4(),
            deployment_id=dep_uuid,
            state=target_state.value,
            version=new_version,
            event_type="STATE_CHANGE",
            error=error,
            created_at=now,
        )
        self.session.add(event)
        await self.session.commit()

        # Re-fetch updated model with relationships
        fresh_stmt = select(Deployment).where(Deployment.id == dep_uuid)
        fresh_res = await self.session.execute(fresh_stmt)
        updated_model = fresh_res.scalar_one()
        return model_to_record(updated_model)


class SyncSqlAlchemyDeploymentStore:
    """Synchronous database-backed deployment store implementing OCC.
    Ideal for Celery worker processes and synchronous unit tests.
    """

    def __init__(self, session: Session) -> None:
        self.session = session

    def create(
        self,
        repository: dict[str, Any],
        initial_commit_sha: Optional[str] = None,
        project_id: Optional[uuid.UUID] = None,
        repository_id: Optional[uuid.UUID] = None,
    ) -> DeploymentRecord:
        dep_id = uuid.uuid4()
        now = datetime.now(timezone.utc)
        model = Deployment(
            id=dep_id,
            project_id=project_id,
            repository_id=repository_id,
            repository_info=repository,
            state=DeploymentState.QUEUED.value,
            version=1,
            initial_commit_sha=initial_commit_sha,
            created_at=now,
            updated_at=now,
        )
        init_event = DeploymentEvent(
            id=uuid.uuid4(),
            deployment_id=dep_id,
            state=DeploymentState.QUEUED.value,
            version=1,
            event_type="STATE_CHANGE",
            payload={"initial_commit_sha": initial_commit_sha},
            created_at=now,
        )
        self.session.add(model)
        self.session.add(init_event)
        self.session.commit()
        self.session.refresh(model)
        return model_to_record(model)

    def get(self, deployment_id: str) -> Optional[DeploymentRecord]:
        try:
            dep_uuid = uuid.UUID(deployment_id)
        except ValueError:
            return None

        stmt = select(Deployment).where(Deployment.id == dep_uuid)
        model = self.session.execute(stmt).scalar_one_or_none()
        if not model:
            return None
        return model_to_record(model)

    def transition(
        self,
        deployment_id: str,
        target_state: DeploymentState,
        expected_version: int,
        error: Optional[str] = None,
        **updates_dict: Any,
    ) -> DeploymentRecord:
        try:
            dep_uuid = uuid.UUID(deployment_id)
        except ValueError:
            raise KeyError(f"Invalid deployment ID format: {deployment_id}")

        stmt = select(Deployment).where(Deployment.id == dep_uuid)
        model = self.session.execute(stmt).scalar_one_or_none()
        if not model:
            raise KeyError(f"Deployment {deployment_id} not found")

        current_state = DeploymentState(model.state)
        if target_state not in ALLOWED_TRANSITIONS[current_state]:
            raise InvalidStateTransitionError(
                f"Cannot transition from {current_state} to {target_state}"
            )

        now = datetime.now(timezone.utc)
        new_version = expected_version + 1

        update_values: dict[str, Any] = {
            "state": target_state.value,
            "version": new_version,
            "updated_at": now,
        }
        if error:
            update_values["error"] = error

        for key, val in updates_dict.items():
            if hasattr(Deployment, key):
                update_values[key] = val

        # Atomic OCC update: only updates if current version matches expected_version
        update_stmt = (
            update(Deployment)
            .where(Deployment.id == dep_uuid, Deployment.version == expected_version)
            .values(**update_values)
        )
        update_result = self.session.execute(update_stmt)

        if update_result.rowcount == 0:
            raise ConcurrencyConflictError(
                f"Version conflict for deployment {deployment_id}: expected {expected_version}"
            )

        # Log transition event
        event = DeploymentEvent(
            id=uuid.uuid4(),
            deployment_id=dep_uuid,
            state=target_state.value,
            version=new_version,
            event_type="STATE_CHANGE",
            error=error,
            created_at=now,
        )
        self.session.add(event)
        self.session.commit()

        # Re-fetch updated model with relationships
        fresh_stmt = select(Deployment).where(Deployment.id == dep_uuid)
        updated_model = self.session.execute(fresh_stmt).scalar_one()
        return model_to_record(updated_model)
