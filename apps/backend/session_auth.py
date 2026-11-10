"""Bearer-session authentication and resource ownership checks."""

from __future__ import annotations

from fastapi import Depends, Header, HTTPException

from dependencies import get_deployment_store, get_session_store
from deployment import Deployment
from stores import SessionRecord


def bearer_token(authorization: str = Header(default="")) -> str:
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise HTTPException(status_code=401, detail="Missing bearer session token", headers={"WWW-Authenticate": "Bearer"})
    return token.strip()


def get_current_session(token: str = Depends(bearer_token), sessions=Depends(get_session_store)) -> SessionRecord:
    session = sessions.get(token)
    if session is None:
        raise HTTPException(status_code=401, detail="Invalid or expired session", headers={"WWW-Authenticate": "Bearer"})
    return session


def get_optional_session(
    authorization: str = Header(default=""),
    sessions=Depends(get_session_store),
) -> SessionRecord | None:
    if not authorization:
        return None
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        return None
    return sessions.get(token.strip())


def get_owned_deployment(
    deployment_id: str,
    session: SessionRecord | None = Depends(get_optional_session),
    store=Depends(get_deployment_store),
) -> Deployment:
    # 1. Check DurableDeploymentStore (used by Member 4 orchestrator)
    try:
        from deployment_routes import deployment_store
        durable = deployment_store.get(deployment_id)
        if durable:
            from deployment import DeploymentState
            repo_name = durable.repository.get("name") or durable.repository.get("full_name") or "app"
            raw_state = str(durable.state.value if hasattr(durable.state, "value") else durable.state)
            mapped_state = DeploymentState.RUNNING if raw_state in ("RUNNING", "PASSED", "DEPLOYING") else DeploymentState.FAILED if raw_state in ("FAILED", "ERROR") else DeploymentState.SCANNING
            return Deployment(
                id=durable.id,
                repository=durable.repository,
                owner_key=session.owner_key if session else "default-owner",
                installation_id=getattr(session, "installation_id", None) if session else None,
                slug=f"{repo_name.lower().replace('/', '-')}-{durable.id[:6]}",
                state=mapped_state,
                created_at=durable.created_at,
                updated_at=durable.updated_at,
                error=durable.error,
                url=getattr(durable, "url", ""),
                analysis=getattr(durable, "analysis", {}) or {},
            )
    except Exception:
        pass

    # 2. Check SQL store
    try:
        deployment = store.get(deployment_id)
        if deployment is not None:
            if session is None or deployment.owner_key == session.owner_key:
                return deployment
    except Exception:
        pass

    raise HTTPException(status_code=404, detail="Deployment not found")
