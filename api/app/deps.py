"""
app/deps.py — FastAPI dependencies (auth, tenancy, LLM, ATS connector, repo).

OAuth verification is sketched as a bearer-token decode. Wire your IdP
(Auth0/Clerk/Cognito) JWKS validation in `_verify_token`.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional

from fastapi import Depends, Header, HTTPException

from app.config import get_settings
from app.db import Database, PgRepository
from app.llm import ClaudeLLM, StubLLM
from ats.registry import get_connector
from ats.base import ATSConnector

_settings = get_settings()
_db: Optional[Database] = None


def get_db() -> Database:
    global _db
    if _db is None:
        _db = Database(_settings.database_url)
    return _db


@dataclass
class CurrentUser:
    id: str
    organization_id: str
    role: str          # 'admin' | 'recruiter' | 'hiring_manager'
    email: str


def _verify_token(token: str) -> dict:
    from app.auth import verify_token, AuthError
    try:
        c = verify_token(token)
    except AuthError as exc:
        raise HTTPException(status_code=401, detail=str(exc))
    return {"org": c.org, "user": c.user, "role": c.role, "email": c.email}


def get_current_user(authorization: str = Header(default="")) -> CurrentUser:
    if not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="missing bearer token")
    claims = _verify_token(authorization[7:])
    return CurrentUser(id=claims["user"], organization_id=claims["org"],
                       role=claims["role"], email=claims["email"])


def require_admin(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="admin only")
    return user


def get_repo(user: CurrentUser = Depends(get_current_user)) -> PgRepository:
    return PgRepository(get_db(), user.organization_id)


def get_llm():
    if _settings.anthropic_api_key:
        return ClaudeLLM(_settings.anthropic_api_key, _settings.llm_model)
    return StubLLM()   # dev fallback


def get_ats_connector(user: CurrentUser = Depends(get_current_user)) -> ATSConnector:
    # Load the org's active integration row, then build the connector.
    db = get_db()
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute(
            """SELECT provider, credentials FROM ats_integrations
               WHERE organization_id = %s AND is_active = true
               ORDER BY created_at DESC LIMIT 1""",
            (user.organization_id,),
        )
        row = cur.fetchone()
    if not row:
        raise HTTPException(status_code=409, detail="no active ATS integration configured")
    provider, credentials = row
    return get_connector(provider, credentials)
