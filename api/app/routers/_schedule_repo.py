"""app/routers/_schedule_repo.py — Postgres implementation of SchedulingRepo."""
from __future__ import annotations
from datetime import datetime
import json


class PgSchedulingRepo:
    def __init__(self, db, organization_id: str):
        self.db = db
        self.org = organization_id

    def create_interview(self, application_id, interviewer_id, starts_at,
                         duration_minutes, location_or_link) -> str:
        with self.db.pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                """INSERT INTO interviews (organization_id, application_id, interviewer_id,
                       scheduled_at, duration_minutes, location_or_link, status)
                   VALUES (%s,%s,%s,%s,%s,%s,'confirmed') RETURNING id""",
                (self.org, application_id, interviewer_id, starts_at,
                 duration_minutes, location_or_link),
            )
            iv_id = str(cur.fetchone()[0])
            cur.execute("UPDATE applications SET stage='interview_scheduled', updated_at=now() "
                        "WHERE id=%s", (application_id,))
            return iv_id

    def mark_slot_selected(self, slot_id: str) -> None:
        with self.db.pool.connection() as conn, conn.cursor() as cur:
            cur.execute("UPDATE interview_slots SET is_selected=true WHERE id=%s", (slot_id,))

    def queue_email(self, application_id: str, comm_type: str, variables: dict) -> None:
        with self.db.pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                """INSERT INTO communications (organization_id, application_id, type,
                       to_email, subject, body_html, status)
                   VALUES (%s,%s,%s,%s,%s,%s,'queued')""",
                (self.org, application_id, comm_type, variables.get("to_email", ""),
                 f"{variables.get('job_title','')} — interview", ""),
            )

    def add_timeline(self, application_id, event_type, actor_type, detail) -> None:
        with self.db.pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                """INSERT INTO timeline_events (organization_id, application_id, event_type,
                       actor_type, detail) VALUES (%s,%s,%s,%s,%s)""",
                (self.org, application_id, event_type, actor_type, json.dumps(detail)),
            )
