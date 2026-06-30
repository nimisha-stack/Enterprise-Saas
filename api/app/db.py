"""
app/db.py — Postgres-backed repository + connection pool.

Implements the screening `Repository` protocol against the Phase 1 schema.
Uses psycopg v3 (sync) which FastAPI runs in a threadpool for `def` endpoints.
"""
from __future__ import annotations
from typing import Optional
import json

from ats.base import ATSCandidate


class Database:
    def __init__(self, dsn: str):
        import psycopg_pool  # lazy
        # `prepare_threshold=None` disables prepared statements, which is required
        # when connecting through a transaction-mode pooler (e.g. Supabase Supavisor
        # on port 6543). Harmless on a direct connection.
        self.pool = psycopg_pool.ConnectionPool(
            dsn, min_size=1, max_size=10, open=True,
            configure=lambda conn: setattr(conn, "prepare_threshold", None),
        )

    def close(self):
        self.pool.close()


class PgRepository:
    """Repository scoped to one organization."""

    def __init__(self, db: Database, organization_id: str):
        self.db = db
        self.org = organization_id

    def upsert_candidate(self, c: ATSCandidate) -> str:
        with self.db.pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO candidates (organization_id, ats_external_id, full_name,
                    email, phone, current_company, current_location, resume_file_url, resume_text)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (organization_id, ats_external_id)
                DO UPDATE SET full_name = EXCLUDED.full_name,
                              email = EXCLUDED.email,
                              resume_text = EXCLUDED.resume_text
                RETURNING id
                """,
                (self.org, c.external_id, c.full_name, c.email, c.phone,
                 c.current_company, c.current_location, c.resume_file_url, c.resume_text),
            )
            return str(cur.fetchone()[0])

    def upsert_application(self, job_id: str, candidate_id: str, result: dict) -> str:
        with self.db.pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO applications (organization_id, job_id, candidate_id, stage,
                    fit_score, ai_decision, ai_summary, strengths, weaknesses, reasons, recommendation)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (job_id, candidate_id) DO UPDATE SET
                    stage = EXCLUDED.stage, fit_score = EXCLUDED.fit_score,
                    ai_decision = EXCLUDED.ai_decision, ai_summary = EXCLUDED.ai_summary,
                    strengths = EXCLUDED.strengths, weaknesses = EXCLUDED.weaknesses,
                    reasons = EXCLUDED.reasons, recommendation = EXCLUDED.recommendation,
                    updated_at = now()
                RETURNING id
                """,
                (self.org, job_id, candidate_id, result["stage"], result["fit_score"],
                 result["ai_decision"], result["ai_summary"], result["strengths"],
                 result["weaknesses"], [result["reasons"]], result["ai_summary"]),
            )
            app_id = str(cur.fetchone()[0])
            cur.execute(
                """
                INSERT INTO score_breakdown (application_id, technical_skills,
                    relevant_experience, domain_fit, education, career_stability,
                    leadership, communication, location_notice, mandatory_matched,
                    missing_mandatory, weights_snapshot)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (application_id) DO UPDATE SET
                    technical_skills = EXCLUDED.technical_skills,
                    missing_mandatory = EXCLUDED.missing_mandatory
                """,
                (app_id, *(result["breakdown"].get(k) for k in (
                    "technical_skills", "relevant_experience", "domain_fit", "education",
                    "career_stability", "leadership", "communication", "location_notice")),
                 len(result["missing_mandatory"]) == 0, result["missing_mandatory"],
                 json.dumps(result["breakdown"])),
            )
            return app_id

    def add_timeline(self, application_id: str, event_type: str, actor_type: str, detail: dict):
        with self.db.pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                """INSERT INTO timeline_events (organization_id, application_id,
                       event_type, actor_type, detail) VALUES (%s,%s,%s,%s,%s)""",
                (self.org, application_id, event_type, actor_type, json.dumps(detail)),
            )

    def queue_email(self, application_id: str, email_type: str, payload: dict):
        with self.db.pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                """INSERT INTO communications (organization_id, application_id, type,
                       to_email, subject, body_html, status)
                   VALUES (%s,%s,%s,%s,%s,%s,'queued')""",
                (self.org, application_id, email_type, payload.get("to_email") or "",
                 f"{payload.get('job_title','')} — update", "", ),
            )
