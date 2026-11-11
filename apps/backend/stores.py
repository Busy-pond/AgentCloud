"""Session, remediation-job and app-secret stores.

Each store has an in-memory implementation (unit tests, single-process dev) and a SQL one
(Postgres in production). Deployment records live in ``deployment.py`` (in-memory) and
``deployment_store_sql.py`` (SQL).
"""

from __future__ import annotations

import hashlib
import re
import secrets as pysecrets
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from threading import RLock
from typing import Any, Protocol

from cryptography.fernet import Fernet, InvalidToken

LOGIN_CODE_TTL = timedelta(minutes=2)
ENV_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,127}$")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def as_utc(value: datetime | None) -> datetime | None:
    """SQLite drops tzinfo; normalise everything we read back to aware UTC."""
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


# ---------------------------------------------------------------------------
# Sessions
# ---------------------------------------------------------------------------

@dataclass
class SessionRecord:
    id: str
    installation_id: int
    github_user_id: int | None = None
    github_login: str | None = None
    created_at: datetime = field(default_factory=utcnow)
    expires_at: datetime = field(default_factory=utcnow)
    owner_key_override: str | None = None
    role: str = "user"

    @property
    def owner_key(self) -> str:
        """Who owns resources created in this session."""
        if self.owner_key_override:
            return self.owner_key_override
        if self.github_user_id is not None:
            return f"user:{self.github_user_id}"
        return f"installation:{self.installation_id}"

    @property
    def is_admin(self) -> bool:
        return self.role.lower() == "admin"


class SessionStore(Protocol):
    def create(self, installation_id: int, github_user_id: int | None = None, github_login: str | None = None) -> tuple[str, SessionRecord]:
        """Create a pending session; returns a short-lived one-time login code (not the bearer token)."""

    def redeem_login_code(self, code: str) -> tuple[str, SessionRecord] | None:
        """Exchange the login code for a fresh bearer token (single use)."""

    def get(self, token: str) -> SessionRecord | None: ...

    def revoke(self, token: str) -> None: ...


class InMemorySessionStore:
    def __init__(self, ttl_hours: int = 24) -> None:
        self.ttl = timedelta(hours=ttl_hours)
        self._lock = RLock()
        self._rows: dict[str, dict[str, Any]] = {}

    def create(self, installation_id, github_user_id=None, github_login=None):
        code = pysecrets.token_urlsafe(32)
        now = utcnow()
        record = SessionRecord(str(uuid.uuid4()), int(installation_id), github_user_id, github_login, now, now + self.ttl)
        with self._lock:
            self._rows[record.id] = {
                "record": record,
                "token_hash": None,
                "code_hash": hash_token(code),
                "code_expires": now + LOGIN_CODE_TTL,
            }
        return code, record

    def redeem_login_code(self, code):
        code_hash = hash_token(code)
        with self._lock:
            for row in self._rows.values():
                if row["code_hash"] == code_hash:
                    row["code_hash"] = None
                    if row["code_expires"] < utcnow():
                        return None
                    token = pysecrets.token_urlsafe(32)
                    row["token_hash"] = hash_token(token)
                    return token, row["record"]
        return None

    def get(self, token):
        token_hash = hash_token(token)
        with self._lock:
            for row in self._rows.values():
                if row["token_hash"] == token_hash:
                    return row["record"] if row["record"].expires_at > utcnow() else None
        return None

    def revoke(self, token):
        token_hash = hash_token(token)
        with self._lock:
            for key, row in list(self._rows.items()):
                if row["token_hash"] == token_hash:
                    del self._rows[key]


class SqlSessionStore:
    def __init__(self, database, ttl_hours: int = 24) -> None:
        self.db = database
        self.ttl = timedelta(hours=ttl_hours)

    @staticmethod
    def _record(row) -> SessionRecord:
        return SessionRecord(row.id, row.installation_id, row.github_user_id, row.github_login, as_utc(row.created_at), as_utc(row.expires_at))

    def create(self, installation_id, github_user_id=None, github_login=None):
        from db_models import SessionRow

        code = pysecrets.token_urlsafe(32)
        now = utcnow()
        row = SessionRow(
            id=str(uuid.uuid4()),
            installation_id=int(installation_id),
            github_user_id=github_user_id,
            github_login=github_login,
            login_code_hash=hash_token(code),
            login_code_expires_at=now + LOGIN_CODE_TTL,
            created_at=now,
            expires_at=now + self.ttl,
        )
        with self.db.session() as s:
            s.add(row)
            s.commit()
            return code, self._record(row)

    def redeem_login_code(self, code):
        from db_models import SessionRow

        with self.db.session() as s:
            row = s.query(SessionRow).filter(SessionRow.login_code_hash == hash_token(code)).with_for_update().one_or_none()
            if row is None:
                return None
            row.login_code_hash = None
            if as_utc(row.login_code_expires_at) < utcnow():
                s.commit()
                return None
            token = pysecrets.token_urlsafe(32)
            row.token_hash = hash_token(token)
            s.commit()
            return token, self._record(row)

    def get(self, token):
        from db_models import SessionRow

        with self.db.session() as s:
            row = s.query(SessionRow).filter(SessionRow.token_hash == hash_token(token)).one_or_none()
            if row is None or as_utc(row.expires_at) <= utcnow():
                return None
            return self._record(row)

    def revoke(self, token):
        from db_models import SessionRow

        with self.db.session() as s:
            s.query(SessionRow).filter(SessionRow.token_hash == hash_token(token)).delete()
            s.commit()

    def purge_expired(self) -> int:
        from db_models import SessionRow

        with self.db.session() as s:
            count = s.query(SessionRow).filter(SessionRow.expires_at <= utcnow()).delete()
            s.commit()
            return count


# ---------------------------------------------------------------------------
# Remediation jobs
# ---------------------------------------------------------------------------

@dataclass
class RemediationJob:
    id: str
    deployment_id: str
    sandbox_id: str | None
    status: str
    result: dict[str, Any] | None = None
    error: str | None = None
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)


class RemediationJobStore(Protocol):
    def save(self, deployment_id: str, sandbox_id: str | None, status: str, result: dict | None = None, error: str | None = None) -> RemediationJob: ...

    def latest(self, deployment_id: str) -> RemediationJob | None: ...


class InMemoryRemediationJobStore:
    def __init__(self) -> None:
        self._lock = RLock()
        self._jobs: dict[str, list[RemediationJob]] = {}

    def save(self, deployment_id, sandbox_id, status, result=None, error=None):
        job = RemediationJob(str(uuid.uuid4()), deployment_id, sandbox_id, str(status), result, error)
        with self._lock:
            self._jobs.setdefault(deployment_id, []).append(job)
        return job

    def latest(self, deployment_id):
        with self._lock:
            jobs = self._jobs.get(deployment_id) or []
            return jobs[-1] if jobs else None

    def delete_for(self, deployment_id: str) -> None:
        with self._lock:
            self._jobs.pop(deployment_id, None)


class SqlRemediationJobStore:
    def __init__(self, database) -> None:
        self.db = database

    @staticmethod
    def _job(row) -> RemediationJob:
        return RemediationJob(row.id, row.deployment_id, row.sandbox_id, row.status, row.result, row.error, as_utc(row.created_at), as_utc(row.updated_at))

    def save(self, deployment_id, sandbox_id, status, result=None, error=None):
        from db_models import RemediationJobRow

        now = utcnow()
        row = RemediationJobRow(
            id=str(uuid.uuid4()), deployment_id=deployment_id, sandbox_id=sandbox_id, status=str(status),
            result=result, error=error, created_at=now, updated_at=now,
        )
        with self.db.session() as s:
            s.add(row)
            s.commit()
            return self._job(row)

    def latest(self, deployment_id):
        from db_models import RemediationJobRow

        with self.db.session() as s:
            row = (
                s.query(RemediationJobRow)
                .filter(RemediationJobRow.deployment_id == deployment_id)
                .order_by(RemediationJobRow.created_at.desc())
                .first()
            )
            return self._job(row) if row else None

    def delete_for(self, deployment_id: str) -> None:
        from db_models import RemediationJobRow

        with self.db.session() as s:
            s.query(RemediationJobRow).filter(RemediationJobRow.deployment_id == deployment_id).delete()
            s.commit()


# ---------------------------------------------------------------------------
# App secrets (Fernet-encrypted at rest, never returned by the API)
# ---------------------------------------------------------------------------

class SecretsUnavailableError(RuntimeError):
    """SECRETS_ENCRYPTION_KEY is missing or invalid."""


class _Cipher:
    def __init__(self, key: str | None) -> None:
        self._fernet = None
        if key:
            try:
                self._fernet = Fernet(key.encode() if isinstance(key, str) else key)
            except (ValueError, TypeError) as exc:
                raise SecretsUnavailableError("SECRETS_ENCRYPTION_KEY is not a valid Fernet key") from exc

    def _require(self) -> Fernet:
        if self._fernet is None:
            raise SecretsUnavailableError("SECRETS_ENCRYPTION_KEY is not configured")
        return self._fernet

    def encrypt(self, value: str) -> str:
        return self._require().encrypt(value.encode()).decode()

    def decrypt(self, token: str) -> str:
        try:
            return self._require().decrypt(token.encode()).decode()
        except InvalidToken as exc:
            raise SecretsUnavailableError("Stored secret cannot be decrypted with the current key") from exc


def validate_secret_values(values: dict[str, str]) -> dict[str, str]:
    for key, value in values.items():
        if not ENV_KEY_RE.match(key):
            raise ValueError(f"Invalid environment variable name: {key!r}")
        if not isinstance(value, str) or len(value) > 16_384:
            raise ValueError(f"Invalid value for {key}")
    return values


class SecretStore(Protocol):
    def set_many(self, deployment_id: str, values: dict[str, str]) -> list[str]: ...

    def keys(self, deployment_id: str) -> list[str]: ...

    def get_all(self, deployment_id: str) -> dict[str, str]: ...

    def delete_all(self, deployment_id: str) -> None: ...


class InMemorySecretStore:
    def __init__(self, encryption_key: str | None = None) -> None:
        self._cipher = _Cipher(encryption_key)
        self._lock = RLock()
        self._data: dict[str, dict[str, str]] = {}

    def set_many(self, deployment_id, values):
        validate_secret_values(values)
        encrypted = {k: self._cipher.encrypt(v) for k, v in values.items()}
        with self._lock:
            self._data.setdefault(deployment_id, {}).update(encrypted)
            return sorted(self._data[deployment_id])

    def keys(self, deployment_id):
        with self._lock:
            return sorted(self._data.get(deployment_id, {}))

    def get_all(self, deployment_id):
        with self._lock:
            items = dict(self._data.get(deployment_id, {}))
        return {k: self._cipher.decrypt(v) for k, v in items.items()}

    def delete_all(self, deployment_id):
        with self._lock:
            self._data.pop(deployment_id, None)


class SqlSecretStore:
    def __init__(self, database, encryption_key: str | None = None) -> None:
        self.db = database
        self._cipher = _Cipher(encryption_key)

    def set_many(self, deployment_id, values):
        from db_models import AppSecretRow

        validate_secret_values(values)
        now = utcnow()
        with self.db.session() as s:
            existing = {r.key: r for r in s.query(AppSecretRow).filter(AppSecretRow.deployment_id == deployment_id)}
            for key, value in values.items():
                token = self._cipher.encrypt(value)
                if key in existing:
                    existing[key].value_encrypted = token
                    existing[key].updated_at = now
                else:
                    s.add(AppSecretRow(deployment_id=deployment_id, key=key, value_encrypted=token, created_at=now, updated_at=now))
            s.commit()
        return self.keys(deployment_id)

    def keys(self, deployment_id):
        from db_models import AppSecretRow

        with self.db.session() as s:
            return sorted(r.key for r in s.query(AppSecretRow.key).filter(AppSecretRow.deployment_id == deployment_id))

    def get_all(self, deployment_id):
        from db_models import AppSecretRow

        with self.db.session() as s:
            rows = s.query(AppSecretRow).filter(AppSecretRow.deployment_id == deployment_id).all()
            return {r.key: self._cipher.decrypt(r.value_encrypted) for r in rows}

    def delete_all(self, deployment_id):
        from db_models import AppSecretRow

        with self.db.session() as s:
            s.query(AppSecretRow).filter(AppSecretRow.deployment_id == deployment_id).delete()
            s.commit()
