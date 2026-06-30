"""app/config.py — environment-driven settings."""
from __future__ import annotations
from functools import lru_cache
import os


class Settings:
    database_url: str = os.getenv("DATABASE_URL", "postgresql://localhost/recruit")
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    llm_model: str = os.getenv("LLM_MODEL", "claude-sonnet-4-6")
    llm_provider: str = os.getenv("LLM_PROVIDER", "")          # "openai" | "anthropic" | "stub"
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    oauth_issuer: str = os.getenv("OAUTH_ISSUER", "")
    oauth_audience: str = os.getenv("OAUTH_AUDIENCE", "")
    auth_mode: str = os.getenv("AUTH_MODE", "dev")          # "dev" | "oidc"
    claim_org: str = os.getenv("OAUTH_CLAIM_ORG", "org_id")
    claim_role: str = os.getenv("OAUTH_CLAIM_ROLE", "role")
    cors_origins: list[str] = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")


@lru_cache
def get_settings() -> Settings:
    return Settings()
