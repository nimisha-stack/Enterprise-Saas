"""
app/workers/pg_repos.py — Postgres-backed repos for the email + reminder workers,
so the background scheduler runs against the real communications table.
"""
from __future__ import annotations
from datetime import datetime
from typing import Optional

from app.workers.email_worker import QueuedEmail
from app.workers.reminder_worker import DueReminder

REMINDABLE = ("shortlisted", "interview_invite")


class PgEmailRepo:
    def __init__(self, db):
        self.db = db

    def fetch_queued(self, limit: int = 50) -> list[QueuedEmail]:
        with self.db.pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                """SELECT cm.id, cm.type, cm.to_email, c.full_name, j.title, j.company_name
                   FROM communications cm
                   JOIN applications a ON a.id = cm.application_id
                   JOIN candidates c   ON c.id = a.candidate_id
                   JOIN jobs j         ON j.id = a.job_id
                   WHERE cm.status='queued' ORDER BY cm.created_at LIMIT %s""",
                (limit,),
            )
            rows = cur.fetchall()
        return [
            QueuedEmail(
                id=str(r[0]), comm_type=r[1], to_email=r[2] or "",
                variables={"candidate_name": r[3], "job_title": r[4], "company_name": r[5],
                           "role_details": "", "duration": "45", "to_email": r[2] or ""},
            )
            for r in rows
        ]

    def mark_sent(self, comm_id, provider_message_id, subject, body_html, reminder_due_at):
        with self.db.pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                """UPDATE communications SET status='sent', provider_message_id=%s,
                   subject=%s, body_html=%s, reminder_due_at=%s, sent_at=now()
                   WHERE id=%s""",
                (provider_message_id, subject, body_html, reminder_due_at, comm_id),
            )

    def mark_failed(self, comm_id, error):
        with self.db.pool.connection() as conn, conn.cursor() as cur:
            cur.execute("UPDATE communications SET status='failed' WHERE id=%s", (comm_id,))


class PgReminderRepo:
    def __init__(self, db):
        self.db = db

    def fetch_due_reminders(self, now: datetime) -> list[DueReminder]:
        with self.db.pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                """SELECT cm.id, cm.application_id, cm.to_email, c.full_name, j.title, j.company_name
                   FROM communications cm
                   JOIN applications a ON a.id = cm.application_id
                   JOIN candidates c   ON c.id = a.candidate_id
                   JOIN jobs j         ON j.id = a.job_id
                   WHERE cm.status='sent' AND cm.replied_at IS NULL
                     AND cm.reminder_due_at IS NOT NULL AND cm.reminder_due_at <= %s
                     AND cm.type = ANY(%s)""",
                (now, list(REMINDABLE)),
            )
            rows = cur.fetchall()
        return [DueReminder(str(r[0]), str(r[1]), r[2] or "",
                            {"candidate_name": r[3], "job_title": r[4], "company_name": r[5],
                             "to_email": r[2] or ""}) for r in rows]

    def queue_reminder(self, application_id, to_email, variables):
        with self.db.pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                """INSERT INTO communications (organization_id, application_id, type, to_email,
                       subject, body_html, status)
                   SELECT a.organization_id, %s, 'reminder', %s,
                          %s, '', 'queued' FROM applications a WHERE a.id=%s""",
                (application_id, to_email, f"Following up — {variables.get('job_title','')}", application_id),
            )

    def clear_reminder(self, communication_id):
        with self.db.pool.connection() as conn, conn.cursor() as cur:
            cur.execute("UPDATE communications SET reminder_due_at=NULL WHERE id=%s", (communication_id,))
