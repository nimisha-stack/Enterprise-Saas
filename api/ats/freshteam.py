"""
ats/freshteam.py — Freshteam connector.

Maps the Freshteam REST API onto the ATSConnector contract. Network calls use
httpx. Field names follow Freshteam's documented applicant/job_posting shapes;
confirm against your tenant's API version and adjust the *_MAP constants only —
the methods stay the same.

Auth: Freshteam uses a bearer token. credentials = {"domain": "...", "token": "..."}
Base URL: https://{domain}.freshteam.com/api
"""
from __future__ import annotations
from typing import Optional
import httpx

from .base import ATSConnector, ATSJob, ATSCandidate


class FreshteamConnector(ATSConnector):
    provider = "freshteam"

    # Map our normalized stages -> Freshteam stage labels (tenant-configurable)
    STAGE_MAP = {
        "applied":             "Applied",
        "screened":            "Screening",
        "shortlisted":         "Shortlisted",
        "interview_scheduled": "Interview Scheduled",
        "interview_completed": "Interviewed",
        "offer":               "Offered",
        "joined":              "Hired",
        "rejected":            "Rejected",
    }

    def __init__(self, credentials: dict, timeout: float = 20.0):
        super().__init__(credentials)
        domain = credentials["domain"]
        self.base_url = f"https://{domain}.freshteam.com/api"
        self._client = httpx.Client(
            base_url=self.base_url,
            headers={"Authorization": f"Bearer {credentials['token']}",
                     "Content-Type": "application/json"},
            timeout=timeout,
        )

    # --- reads ----------------------------------------------------------
    def fetch_jobs(self) -> list[ATSJob]:
        r = self._client.get("/job_postings", params={"status": "published"})
        r.raise_for_status()
        out: list[ATSJob] = []
        for j in r.json():
            out.append(ATSJob(
                external_id=str(j["id"]),
                title=j.get("title", ""),
                company_name=j.get("company_name") or self.credentials.get("company_name", ""),
                jd_text=_strip_html(j.get("description", "")),
                location=(j.get("branch") or {}).get("city"),
                raw=j,
            ))
        return out

    def fetch_candidates(self, job_external_id: str) -> list[ATSCandidate]:
        # Freshteam paginates applicants; loop until empty page.
        out: list[ATSCandidate] = []
        page = 1
        while True:
            r = self._client.get("/applicants",
                                  params={"job_id": job_external_id, "page": page})
            r.raise_for_status()
            batch = r.json()
            if not batch:
                break
            for a in batch:
                out.append(self._to_candidate(a))
            page += 1
        return out

    def _to_candidate(self, a: dict) -> ATSCandidate:
        name = " ".join(filter(None, [a.get("first_name"), a.get("last_name")])).strip()
        return ATSCandidate(
            external_id=str(a["id"]),
            full_name=name or a.get("name", "Unknown"),
            email=a.get("email"),
            phone=a.get("mobile") or a.get("phone"),
            current_company=a.get("current_company"),
            current_location=a.get("location"),
            resume_text=self._fetch_resume_text(a),
            resume_file_url=(a.get("resume") or {}).get("url"),
            applied_at=a.get("created_at"),
            raw=a,
        )

    def _fetch_resume_text(self, a: dict) -> str:
        # Prefer a pre-parsed text field; fall back to the profile summary.
        if a.get("resume_text"):
            return a["resume_text"]
        parts = [a.get("summary", ""), a.get("skills", ""), a.get("experience", "")]
        return "\n".join(p for p in parts if p)

    # --- writes ---------------------------------------------------------
    def update_status(self, candidate_external_id: str, job_external_id: str,
                      normalized_stage: str) -> None:
        stage = self.to_vendor_stage(normalized_stage)
        r = self._client.put(f"/applicants/{candidate_external_id}",
                             json={"stage": stage})
        r.raise_for_status()

    def add_note(self, candidate_external_id: str, job_external_id: str,
                 note: str) -> None:
        r = self._client.post(f"/applicants/{candidate_external_id}/notes",
                             json={"content": note})
        r.raise_for_status()

    def add_score(self, candidate_external_id: str, job_external_id: str,
                  score: float, breakdown: dict) -> None:
        # Freshteam has no native AI-score field; persist as a structured note +
        # a custom field if the tenant has one configured.
        lines = [f"{k.replace('_',' ').title()}: {v}" for k, v in breakdown.items()]
        note = f"AI Fit Score: {score}/100\n" + "\n".join(lines)
        self.add_note(candidate_external_id, job_external_id, note)
        # Optional custom field write (no-op if not configured)
        cf = self.credentials.get("score_custom_field")
        if cf:
            self._client.put(f"/applicants/{candidate_external_id}",
                             json={"custom_fields": {cf: score}}).raise_for_status()

    def upload_interview_feedback(self, candidate_external_id: str,
                                  job_external_id: str, feedback: dict) -> None:
        r = self._client.post(f"/applicants/{candidate_external_id}/interviews/feedback",
                             json=feedback)
        r.raise_for_status()

    def trigger_email(self, candidate_external_id: str, job_external_id: str,
                      template_type: str, payload: dict) -> None:
        # Email is sent by our own worker (Phase 3), not Freshteam, so we record
        # intent as a note for the ATS audit trail.
        self.add_note(candidate_external_id, job_external_id,
                      f"[email queued] {template_type}: {payload.get('subject','')}")

    def close(self):
        self._client.close()


def _strip_html(html: str) -> str:
    import re
    text = re.sub(r"<[^>]+>", " ", html or "")
    return re.sub(r"\s+", " ", text).strip()
