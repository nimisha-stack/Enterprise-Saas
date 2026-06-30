"""
app/workers/scheduler.py — single tick that runs the background jobs. In
production wire `tick()` to Celery beat / cron / a systemd timer (e.g. every
minute for email, every 30 min for reminders). The loop here is for local dev.
"""
from __future__ import annotations
import time

from app.workers.email_worker import run_email_worker
from app.workers.reminder_worker import run_reminder_worker


def tick(email_repo, reminder_repo, provider, llm=None) -> dict:
    emails = run_email_worker(email_repo, provider, llm)
    reminders = run_reminder_worker(reminder_repo)
    return {"emails": emails, "reminders": reminders}


def run_forever(email_repo, reminder_repo, provider, llm=None, interval_seconds: int = 60):
    while True:
        result = tick(email_repo, reminder_repo, provider, llm)
        print("[worker tick]", result)
        time.sleep(interval_seconds)
