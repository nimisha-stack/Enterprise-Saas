"""
app/services/screening.py — The heart of the agent.

For one job: fetch candidates from whatever ATS is connected, extract resume
signal via the LLM, score with the deterministic engine, categorize per the
rules, persist, push the verdict back to the ATS, and queue automated emails.

Connector-agnostic and DB-agnostic: it depends only on the ATSConnector
contract, the LLMClient protocol, and a Repository protocol.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Protocol, Optional

from ats.base import ATSConnector, ATSCandidate
from app.core.scoring_engine import JobSpec, CandidateSignal, Weights, evaluate, Decision
from app.core import prompts


# --- decision -> normalized ATS stage --------------------------------------
DECISION_TO_STAGE = {
    Decision.AUTO_SHORTLIST:   "shortlisted",
    Decision.RECRUITER_REVIEW: "screened",
    Decision.REJECT:           "rejected",
}
DECISION_TO_EMAIL = {
    Decision.AUTO_SHORTLIST:   "shortlisted",
    Decision.REJECT:           "rejection",
}


@dataclass
class JobRecord:
    """The structured job, already parsed (see jobs router)."""
    id: str
    title: str
    company_name: str
    jd_text: str
    ats_job_external_id: str
    mandatory_skills: list[str]
    preferred_skills: list[str] = field(default_factory=list)
    min_experience: Optional[float] = None
    education_req: Optional[str] = None
    locations: list[str] = field(default_factory=list)
    max_notice_days: Optional[int] = None
    domain: Optional[str] = None


@dataclass
class AutomationFlags:
    auto_shortlist_email: bool = True
    auto_rejection_email: bool = False   # human-in-the-loop by default


class Repository(Protocol):
    def upsert_candidate(self, c: ATSCandidate) -> str: ...
    def upsert_application(self, job_id: str, candidate_id: str, result: dict) -> str: ...
    def add_timeline(self, application_id: str, event_type: str, actor_type: str,
                     detail: dict) -> None: ...
    def queue_email(self, application_id: str, email_type: str, payload: dict) -> None: ...


@dataclass
class ScreeningSummary:
    job_id: str
    total: int = 0
    auto_shortlist: int = 0
    recruiter_review: int = 0
    reject: int = 0
    errors: list[str] = field(default_factory=list)


def _job_spec(job: JobRecord) -> JobSpec:
    return JobSpec(
        mandatory_skills=job.mandatory_skills,
        preferred_skills=job.preferred_skills,
        min_experience=job.min_experience,
        education_req=job.education_req,
        locations=job.locations,
        max_notice_days=job.max_notice_days,
        domain=job.domain,
    )


def _signal_from_extraction(ext: dict, location: Optional[str]) -> CandidateSignal:
    return CandidateSignal(
        skills=ext.get("skills") or [],
        relevant_experience=float(ext.get("relevant_experience") or 0),
        domain=ext.get("domain"),
        education=ext.get("education"),
        avg_tenure_years=ext.get("avg_tenure_years"),
        employment_gap_months=_sum_gaps(ext.get("employment_gaps")),
        leadership_signal=ext.get("leadership_signal"),
        communication_score=ext.get("communication_score"),
        current_location=ext.get("current_location") or location,
        notice_period_days=ext.get("notice_period_days"),
    )


def _sum_gaps(gaps) -> float:
    if not gaps:
        return 0.0
    return float(sum(g.get("months", 0) for g in gaps))


def run_screening(job: JobRecord, connector: ATSConnector, llm, repo: Repository,
                  weights: Weights | None = None,
                  automation: AutomationFlags | None = None) -> ScreeningSummary:
    automation = automation or AutomationFlags()
    spec = _job_spec(job)
    summary = ScreeningSummary(job_id=job.id)

    candidates = connector.fetch_candidates(job.ats_job_external_id)
    summary.total = len(candidates)

    for cand in candidates:
        try:
            _screen_one(job, spec, cand, connector, llm, repo, weights, automation, summary)
        except Exception as exc:                       # one bad resume must not kill the run
            summary.errors.append(f"{cand.external_id}: {exc}")
    return summary


def _screen_one(job, spec, cand: ATSCandidate, connector, llm, repo,
                weights, automation, summary) -> None:
    # 1. extract structured signal from the resume
    ext = llm.extract_json(
        prompts.RESUME_EXTRACT_SYSTEM,
        prompts.resume_extract_user(cand.resume_text, job.mandatory_skills + job.preferred_skills, job.title),
    )
    signal = _signal_from_extraction(ext, cand.current_location)

    # 2. deterministic score + decision
    result = evaluate(spec, signal, weights)
    decision = result.decision

    # 3. persist candidate + application + breakdown + timeline
    candidate_id = repo.upsert_candidate(cand)
    app_payload = {
        "fit_score": result.overall,
        "ai_decision": decision.value,
        "ai_summary": result.recommendation,
        "strengths": result.strengths,
        "weaknesses": result.weaknesses,
        "reasons": result.recommendation,
        "breakdown": result.breakdown,
        "missing_mandatory": result.missing_mandatory,
        "stage": DECISION_TO_STAGE[decision],
    }
    application_id = repo.upsert_application(job.id, candidate_id, app_payload)
    repo.add_timeline(application_id, "screened", "ai",
                      {"score": result.overall, "decision": decision.value})

    # 4. push verdict back to the ATS
    connector.add_score(cand.external_id, job.ats_job_external_id, result.overall, result.breakdown)
    connector.add_note(cand.external_id, job.ats_job_external_id, result.recommendation)
    connector.update_status(cand.external_id, job.ats_job_external_id, DECISION_TO_STAGE[decision])

    # 5. queue automated email per automation flags
    email_type = DECISION_TO_EMAIL.get(decision)
    send = (email_type == "shortlisted" and automation.auto_shortlist_email) or \
           (email_type == "rejection" and automation.auto_rejection_email)
    if email_type and send:
        payload = {"candidate_name": cand.full_name, "job_title": job.title,
                   "company_name": job.company_name, "to_email": cand.email}
        repo.queue_email(application_id, email_type, payload)
        connector.trigger_email(cand.external_id, job.ats_job_external_id, email_type,
                                {"subject": f"{job.title} at {job.company_name}"})
        repo.add_timeline(application_id, f"email_{email_type}", "ai", {"queued": True})

    # 6. tally
    if decision == Decision.AUTO_SHORTLIST:
        summary.auto_shortlist += 1
    elif decision == Decision.RECRUITER_REVIEW:
        summary.recruiter_review += 1
    else:
        summary.reject += 1
