"""
ats/mock.py — In-memory connector used for tests, demos, and the AgentForge-style
demo mode. Implements the full contract with no network. Seed it with jobs and
candidates and inspect what the pipeline wrote back via `.writes`.
"""
from __future__ import annotations
from .base import ATSConnector, ATSJob, ATSCandidate


class MockConnector(ATSConnector):
    provider = "mock"

    STAGE_MAP = {s: s for s in (
        "applied", "screened", "shortlisted", "interview_scheduled",
        "interview_completed", "offer", "joined", "rejected")}

    def __init__(self, credentials: dict | None = None,
                 jobs: list[ATSJob] | None = None,
                 candidates: dict[str, list[ATSCandidate]] | None = None):
        super().__init__(credentials or {})
        self._jobs = jobs or []
        self._candidates = candidates or {}
        # captured side-effects for assertions
        self.writes: list[dict] = []

    def fetch_jobs(self) -> list[ATSJob]:
        return list(self._jobs)

    def fetch_candidates(self, job_external_id: str) -> list[ATSCandidate]:
        return list(self._candidates.get(job_external_id, []))

    def update_status(self, candidate_external_id, job_external_id, normalized_stage):
        self.writes.append({"op": "status", "cand": candidate_external_id,
                            "job": job_external_id, "stage": self.to_vendor_stage(normalized_stage)})

    def add_note(self, candidate_external_id, job_external_id, note):
        self.writes.append({"op": "note", "cand": candidate_external_id,
                            "job": job_external_id, "note": note})

    def add_score(self, candidate_external_id, job_external_id, score, breakdown):
        self.writes.append({"op": "score", "cand": candidate_external_id,
                            "job": job_external_id, "score": score, "breakdown": breakdown})

    def upload_interview_feedback(self, candidate_external_id, job_external_id, feedback):
        self.writes.append({"op": "feedback", "cand": candidate_external_id,
                            "job": job_external_id, "feedback": feedback})

    def trigger_email(self, candidate_external_id, job_external_id, template_type, payload):
        self.writes.append({"op": "email", "cand": candidate_external_id,
                            "job": job_external_id, "template": template_type, "payload": payload})
