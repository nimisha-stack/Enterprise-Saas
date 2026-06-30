"""
ats/base.py — The connector contract.

Business logic (screening, scoring, persistence) speaks ONLY to these normalized
shapes and this abstract interface. Concrete connectors (Freshteam, Greenhouse,
Lever, custom...) translate a vendor API into these shapes. Swap a connector and
nothing in the business layer changes.
"""
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional


# ---------------------------------------------------------------------------
# Normalized shapes — the lingua franca of the system
# ---------------------------------------------------------------------------
@dataclass
class ATSJob:
    external_id: str
    title: str
    company_name: str
    jd_text: str
    location: Optional[str] = None
    raw: dict = field(default_factory=dict)        # original vendor payload


@dataclass
class ATSCandidate:
    external_id: str
    full_name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    current_company: Optional[str] = None
    current_location: Optional[str] = None
    resume_text: str = ""                           # parsed plain text
    resume_file_url: Optional[str] = None
    applied_at: Optional[str] = None
    raw: dict = field(default_factory=dict)


# Normalized stages the system can push back to any ATS. Each connector maps
# these to its own vendor stage names in `STAGE_MAP`.
NORMALIZED_STAGES = (
    "applied", "screened", "shortlisted", "interview_scheduled",
    "interview_completed", "offer", "joined", "rejected",
)


# ---------------------------------------------------------------------------
# The interface every connector implements
# ---------------------------------------------------------------------------
class ATSConnector(ABC):
    provider: str = "base"

    def __init__(self, credentials: dict):
        self.credentials = credentials

    # --- reads ----------------------------------------------------------
    @abstractmethod
    def fetch_jobs(self) -> list[ATSJob]: ...

    @abstractmethod
    def fetch_candidates(self, job_external_id: str) -> list[ATSCandidate]: ...

    # --- writes ---------------------------------------------------------
    @abstractmethod
    def update_status(self, candidate_external_id: str, job_external_id: str,
                      normalized_stage: str) -> None: ...

    @abstractmethod
    def add_note(self, candidate_external_id: str, job_external_id: str,
                 note: str) -> None: ...

    @abstractmethod
    def add_score(self, candidate_external_id: str, job_external_id: str,
                  score: float, breakdown: dict) -> None: ...

    @abstractmethod
    def upload_interview_feedback(self, candidate_external_id: str,
                                  job_external_id: str, feedback: dict) -> None: ...

    @abstractmethod
    def trigger_email(self, candidate_external_id: str, job_external_id: str,
                      template_type: str, payload: dict) -> None: ...

    # --- helper: vendor stage translation ------------------------------
    STAGE_MAP: dict[str, str] = {}

    def to_vendor_stage(self, normalized_stage: str) -> str:
        if normalized_stage not in NORMALIZED_STAGES:
            raise ValueError(f"unknown stage: {normalized_stage}")
        return self.STAGE_MAP.get(normalized_stage, normalized_stage)
