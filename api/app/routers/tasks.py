"""
app/routers/tasks.py — runs ONE email+reminder tick per call. Triggered by a
scheduler (Vercel Cron, or an external pinger like cron-job.org) instead of an
always-on worker loop, so it fits serverless/free hosting.

Secured by CRON_SECRET: callers must send `Authorization: Bearer <CRON_SECRET>`.
If CRON_SECRET is unset (local dev), the check is skipped.
"""
from __future__ import annotations
import os
from fastapi import APIRouter, Header, HTTPException

from app.deps import get_db
from app.workers.pg_repos import PgEmailRepo, PgReminderRepo
from app.workers.scheduler import tick
from app.services.email_provider import SMTPProvider, ConsoleProvider
from app.llm import StubLLM

router = APIRouter(prefix="/tasks", tags=["tasks"])


def _provider():
    host = os.getenv("SMTP_HOST")
    if not host:
        return ConsoleProvider()           # no-op: queue is processed, nothing sent
    return SMTPProvider(
        host=host, port=int(os.getenv("SMTP_PORT", "587")),
        username=os.getenv("SMTP_USER", ""), password=os.getenv("SMTP_PASS", ""),
        from_addr=os.getenv("SMTP_FROM", "talent@example.com"),
    )


@router.get("/tick")
def run_tick(authorization: str = Header(default="")):
    secret = os.getenv("CRON_SECRET")
    if secret and authorization != f"Bearer {secret}":
        raise HTTPException(status_code=401, detail="unauthorized")
    db = get_db()
    return tick(PgEmailRepo(db), PgReminderRepo(db), _provider(), StubLLM())
