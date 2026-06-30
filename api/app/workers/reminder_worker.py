"""
app/workers/reminder_worker.py — finds sent invites that are past their
reminder_due_at with no reply, and queues a single reminder email. Marks the
original so it isn't reminded twice.
"""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol, Optional


@dataclass
class DueReminder:
    communication_id: str
    application_id: str
    to_email: str
    variables: dict           # candidate_name, job_title, company_name


class ReminderRepo(Protocol):
    def fetch_due_reminders(self, now: datetime) -> list[DueReminder]: ...
    def queue_reminder(self, application_id: str, to_email: str, variables: dict) -> None: ...
    def clear_reminder(self, communication_id: str) -> None: ...


def run_reminder_worker(repo: ReminderRepo, now: Optional[datetime] = None) -> dict:
    now = now or datetime.utcnow()
    queued = 0
    for due in repo.fetch_due_reminders(now):
        repo.queue_reminder(due.application_id, due.to_email, due.variables)
        repo.clear_reminder(due.communication_id)   # one reminder only
        queued += 1
    return {"reminders_queued": queued}
