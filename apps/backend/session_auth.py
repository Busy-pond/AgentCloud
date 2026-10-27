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


def get_owned_deployment(
    deployment_id: str,
    session: SessionRecord = Depends(get_current_session),
    store=Depends(get_deployment_store),
) -> Deployment:
    deployment = store.get(deployment_id)
    # Not-found and not-yours look identical so IDs cannot be probed.
    if deployment is None or deployment.owner_key != session.owner_key:
        raise HTTPException(status_code=404, detail="Deployment not found")
    return deployment
