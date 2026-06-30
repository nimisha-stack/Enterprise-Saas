"""
app/workers/email_worker.py — drains queued communications and sends them.

For shortlist invites it sets reminder_due_at = +2 business days so the reminder
worker can follow up if the candidate doesn't reply. Repository access is behind
a protocol so it runs against Postgres in prod and an in-memory store in tests.
"""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol, Optional

from app.services.email_templates import render_template, render_via_llm
from app.services.email_provider import EmailProvider
from app.services.calendar_utils import add_business_days

# comm types that should trigger a follow-up if unanswered
REMINDABLE = {"shortlisted", "interview_invite"}


@dataclass
class QueuedEmail:
    id: str
    comm_type: str
    to_email: str
    variables: dict
    override_template: Optional[tuple[str, str]] = None
    use_llm: bool = False


class EmailRepo(Protocol):
    def fetch_queued(self, limit: int = 50) -> list[QueuedEmail]: ...
    def mark_sent(self, comm_id: str, provider_message_id: str, subject: str,
                  body_html: str, reminder_due_at: Optional[datetime]) -> None: ...
    def mark_failed(self, comm_id: str, error: str) -> None: ...


def run_email_worker(repo: EmailRepo, provider: EmailProvider, llm=None,
                     now: Optional[datetime] = None) -> dict:
    now = now or datetime.utcnow()
    sent, failed = 0, 0
    for email in repo.fetch_queued():
        try:
            if email.use_llm and llm is not None:
                subject, body = render_via_llm(llm, email.comm_type, email.variables)
            else:
                subject, body = render_template(email.comm_type, email.variables,
                                                email.override_template)
            result = provider.send(email.to_email, subject, body)
            reminder_due = (add_business_days(now, 2)
                            if email.comm_type in REMINDABLE else None)
            repo.mark_sent(email.id, result.provider_message_id, subject, body, reminder_due)
            sent += 1
        except Exception as exc:
            repo.mark_failed(email.id, str(exc))
            failed += 1
    return {"sent": sent, "failed": failed}
