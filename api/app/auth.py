"""
app/auth.py — token verification.

Two modes, chosen by AUTH_MODE:
  * "dev"  — decodes an unsigned "org:..;user:..;role:..;email:.." token (local only)
  * "oidc" — validates a real JWT: signature against the issuer's JWKS, plus
             issuer, audience, and expiry. Maps custom claims to org/role.

The OIDC path works with Auth0, Clerk, Cognito, Entra, etc. Point OAUTH_ISSUER at
the issuer and set the claim names your IdP uses for organization and role.
"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
import time

from app.config import get_settings


@dataclass
class Claims:
    org: str
    user: str
    role: str
    email: str


class AuthError(Exception):
    pass


# ---------------------------------------------------------------------------
# Dev mode
# ---------------------------------------------------------------------------
def _verify_dev(token: str) -> Claims:
    try:
        parts = dict(p.split(":", 1) for p in token.split(";") if ":" in p)
        return Claims(org=parts["org"], user=parts["user"],
                      role=parts.get("role", "recruiter"), email=parts.get("email", ""))
    except Exception as exc:
        raise AuthError(f"invalid dev token: {exc}")


# ---------------------------------------------------------------------------
# OIDC mode
# ---------------------------------------------------------------------------
class _JWKSCache:
    """Fetch and cache the issuer's JWKS, refreshing periodically."""
    def __init__(self, jwks_url: str, ttl: int = 3600):
        self.jwks_url, self.ttl = jwks_url, ttl
        self._keys: dict | None = None
        self._fetched_at = 0.0

    def keys(self) -> dict:
        if self._keys is None or (time.time() - self._fetched_at) > self.ttl:
            import httpx
            resp = httpx.get(self.jwks_url, timeout=10)
            resp.raise_for_status()
            self._keys = {k["kid"]: k for k in resp.json()["keys"]}
            self._fetched_at = time.time()
        return self._keys


@lru_cache
def _jwks_cache() -> _JWKSCache:
    s = get_settings()
    issuer = s.oauth_issuer.rstrip("/")
    return _JWKSCache(f"{issuer}/.well-known/jwks.json")


def _verify_oidc(token: str) -> Claims:
    from jose import jwt
    from jose.exceptions import JWTError
    s = get_settings()
    try:
        header = jwt.get_unverified_header(token)
        key = _jwks_cache().keys().get(header["kid"])
        if not key:
            raise AuthError("signing key not found in JWKS")
        payload = jwt.decode(
            token, key, algorithms=[header.get("alg", "RS256")],
            audience=s.oauth_audience, issuer=s.oauth_issuer.rstrip("/"),
        )
    except (JWTError, KeyError) as exc:
        raise AuthError(f"token validation failed: {exc}")

    org = payload.get(s.claim_org) or payload.get("org")
    role = payload.get(s.claim_role) or payload.get("role") or "recruiter"
    if not org:
        raise AuthError("token missing organization claim")
    return Claims(org=org, user=payload["sub"], role=role,
                  email=payload.get("email", ""))


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def verify_token(token: str) -> Claims:
    return _verify_dev(token) if get_settings().auth_mode == "dev" else _verify_oidc(token)
