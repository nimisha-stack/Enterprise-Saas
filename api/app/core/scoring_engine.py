"""
scoring_engine.py — Weighted candidate fit scoring + decision categorization.

Pure, deterministic, and unit-testable. The LLM does *extraction* and *narrative*
(strengths/weaknesses/reasoning); this module does the *math and the rules*, so
the decision is auditable and reproducible. Run `python scoring_engine.py` for a demo.
"""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Optional
import re


# ---------------------------------------------------------------------------
# Config: weights + thresholds (mirror the scoring_weights table)
# ---------------------------------------------------------------------------
@dataclass
class Weights:
    technical_skills: float = 30.0
    relevant_experience: float = 20.0
    domain_fit: float = 15.0
    education: float = 10.0
    career_stability: float = 10.0
    leadership: float = 5.0
    communication: float = 5.0
    location_notice: float = 5.0
    shortlist_threshold: float = 85.0   # score > this AND mandatory matched -> auto shortlist
    review_threshold: float = 70.0      # score in [review, shortlist] -> recruiter review

    def total(self) -> float:
        return (self.technical_skills + self.relevant_experience + self.domain_fit
                + self.education + self.career_stability + self.leadership
                + self.communication + self.location_notice)


class Decision(str, Enum):
    AUTO_SHORTLIST = "auto_shortlist"
    RECRUITER_REVIEW = "recruiter_review"
    REJECT = "reject"


# ---------------------------------------------------------------------------
# Inputs
# ---------------------------------------------------------------------------
@dataclass
class JobSpec:
    mandatory_skills: list[str]
    preferred_skills: list[str] = field(default_factory=list)
    min_experience: Optional[float] = None      # years
    max_experience: Optional[float] = None
    education_req: Optional[str] = None          # e.g. "Bachelor's in CS"
    locations: list[str] = field(default_factory=list)
    max_notice_days: Optional[int] = None
    domain: Optional[str] = None


@dataclass
class CandidateSignal:
    """Structured fields produced by the resume-extraction LLM prompt."""
    skills: list[str]
    relevant_experience: float                   # years relevant to the role
    domain: Optional[str] = None
    education: Optional[str] = None              # highest qualification text
    avg_tenure_years: Optional[float] = None     # job stability proxy
    employment_gap_months: float = 0.0
    leadership_signal: Optional[str] = None      # free text; None/"" -> weak
    communication_score: Optional[float] = None  # 0..100 from resume/screen
    current_location: Optional[str] = None
    notice_period_days: Optional[int] = None


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------
@dataclass
class ScoreResult:
    overall: float
    decision: Decision
    breakdown: dict
    mandatory_matched: bool
    missing_mandatory: list[str]
    strengths: list[str]
    weaknesses: list[str]
    recommendation: str

    def to_dict(self) -> dict:
        d = asdict(self)
        d["decision"] = self.decision.value
        return d


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9+#.]", "", s.lower())


def _skill_set(skills: list[str]) -> set[str]:
    return {_norm(s) for s in skills if s and s.strip()}


def _clamp(x: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, x))


# ---------------------------------------------------------------------------
# Component scorers — each returns 0..100
# ---------------------------------------------------------------------------
def score_technical(job: JobSpec, cand: CandidateSignal) -> tuple[float, list[str]]:
    """Mandatory coverage is the spine; preferred skills add a bonus."""
    cand_skills = _skill_set(cand.skills)
    mand = _skill_set(job.mandatory_skills)
    pref = _skill_set(job.preferred_skills)

    missing = [s for s in job.mandatory_skills if _norm(s) not in cand_skills]
    mand_cov = 1.0 if not mand else (len(mand & cand_skills) / len(mand))
    pref_cov = 0.0 if not pref else (len(pref & cand_skills) / len(pref))

    # 80% of this component is mandatory coverage, 20% is preferred coverage
    score = _clamp(mand_cov * 80 + pref_cov * 20)
    return score, missing


def score_relevant_experience(job: JobSpec, cand: CandidateSignal) -> float:
    if job.min_experience is None:
        return _clamp(cand.relevant_experience / 5.0 * 100)  # generic ramp
    target = job.min_experience
    if cand.relevant_experience >= target:
        # full marks at target; small overshoot bonus, capped
        over = cand.relevant_experience - target
        return _clamp(100 + min(over, 3) * 0)  # at/above target = 100
    # below target: linear penalty
    return _clamp(cand.relevant_experience / target * 100)


def score_domain(job: JobSpec, cand: CandidateSignal) -> float:
    if not job.domain or not cand.domain:
        return 60.0  # neutral when unknown
    return 100.0 if _norm(job.domain) == _norm(cand.domain) else 35.0


def score_education(job: JobSpec, cand: CandidateSignal) -> float:
    if not job.education_req:
        return 75.0
    if not cand.education:
        return 30.0
    req, got = job.education_req.lower(), cand.education.lower()
    ladder = ["high school", "diploma", "bachelor", "master", "phd"]
    req_level = next((i for i, l in enumerate(ladder) if l in req), 2)
    got_level = next((i for i, l in enumerate(ladder) if l in got), -1)
    if got_level < 0:
        return 50.0
    return 100.0 if got_level >= req_level else _clamp(got_level / max(req_level, 1) * 100)


def score_stability(cand: CandidateSignal) -> float:
    s = 100.0
    if cand.avg_tenure_years is not None:
        if cand.avg_tenure_years < 1.0:
            s -= 40
        elif cand.avg_tenure_years < 1.5:
            s -= 20
    if cand.employment_gap_months > 6:
        s -= min((cand.employment_gap_months - 6) * 3, 30)
    return _clamp(s)


def score_leadership(cand: CandidateSignal) -> float:
    if not cand.leadership_signal:
        return 40.0
    text = cand.leadership_signal.lower()
    strong = any(k in text for k in ["led", "managed", "head", "mentor", "owned", "founded"])
    return 90.0 if strong else 65.0


def score_communication(cand: CandidateSignal) -> float:
    return _clamp(cand.communication_score) if cand.communication_score is not None else 65.0


def score_location_notice(job: JobSpec, cand: CandidateSignal) -> float:
    loc = 100.0
    if job.locations and cand.current_location:
        loc = 100.0 if any(_norm(l) == _norm(cand.current_location) for l in job.locations) else 40.0
    notice = 100.0
    if job.max_notice_days is not None and cand.notice_period_days is not None:
        if cand.notice_period_days > job.max_notice_days:
            over = cand.notice_period_days - job.max_notice_days
            notice = _clamp(100 - over * 1.5)
    return (loc + notice) / 2


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------
def evaluate(job: JobSpec, cand: CandidateSignal, w: Weights | None = None) -> ScoreResult:
    w = w or Weights()
    assert abs(w.total() - 100.0) < 0.01, f"weights must sum to 100, got {w.total()}"

    tech, missing = score_technical(job, cand)
    rel = score_relevant_experience(job, cand)
    dom = score_domain(job, cand)
    edu = score_education(job, cand)
    stab = score_stability(cand)
    lead = score_leadership(cand)
    comm = score_communication(cand)
    locn = score_location_notice(job, cand)

    overall = round(
        tech * w.technical_skills / 100
        + rel * w.relevant_experience / 100
        + dom * w.domain_fit / 100
        + edu * w.education / 100
        + stab * w.career_stability / 100
        + lead * w.leadership / 100
        + comm * w.communication / 100
        + locn * w.location_notice / 100,
        2,
    )

    mandatory_matched = len(missing) == 0

    # ---- Decision rules (spec) -------------------------------------------
    # Missing any mandatory skill -> Reject regardless of score.
    # score > shortlist_threshold AND mandatory matched -> Auto Shortlist.
    # review_threshold..shortlist_threshold              -> Recruiter Review.
    # < review_threshold                                 -> Reject.
    if not mandatory_matched:
        decision = Decision.REJECT
    elif overall > w.shortlist_threshold:
        decision = Decision.AUTO_SHORTLIST
    elif overall >= w.review_threshold:
        decision = Decision.RECRUITER_REVIEW
    else:
        decision = Decision.REJECT

    comps = {
        "technical_skills": round(tech, 1),
        "relevant_experience": round(rel, 1),
        "domain_fit": round(dom, 1),
        "education": round(edu, 1),
        "career_stability": round(stab, 1),
        "leadership": round(lead, 1),
        "communication": round(comm, 1),
        "location_notice": round(locn, 1),
    }
    strengths = [k.replace("_", " ").title() for k, v in comps.items() if v >= 80]
    weaknesses = [k.replace("_", " ").title() for k, v in comps.items() if v < 55]

    if not mandatory_matched:
        rec = f"Do not proceed — missing mandatory skill(s): {', '.join(missing)}."
    elif decision == Decision.AUTO_SHORTLIST:
        rec = "Strong fit. Auto-shortlist and request interview availability."
    elif decision == Decision.RECRUITER_REVIEW:
        rec = "Borderline fit. Recommend recruiter review before shortlisting."
    else:
        rec = "Below bar for this role. Recommend rejection with courteous email."

    return ScoreResult(
        overall=overall,
        decision=decision,
        breakdown=comps,
        mandatory_matched=mandatory_matched,
        missing_mandatory=missing,
        strengths=strengths,
        weaknesses=weaknesses,
        recommendation=rec,
    )


# ---------------------------------------------------------------------------
# Demo
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import json

    job = JobSpec(
        mandatory_skills=["Python", "FastAPI", "PostgreSQL"],
        preferred_skills=["React", "AWS", "Docker"],
        min_experience=4,
        education_req="Bachelor's in Computer Science",
        locations=["Gurugram", "Remote"],
        max_notice_days=45,
        domain="B2B SaaS",
    )

    strong = CandidateSignal(
        skills=["Python", "FastAPI", "PostgreSQL", "React", "Docker", "AWS"],
        relevant_experience=6, domain="B2B SaaS", education="Bachelor's in Computer Science",
        avg_tenure_years=2.8, leadership_signal="Led a team of 5 engineers",
        communication_score=85, current_location="Gurugram", notice_period_days=30,
    )
    borderline = CandidateSignal(
        skills=["Python", "FastAPI", "PostgreSQL"], relevant_experience=3,
        domain="Fintech", education="Bachelor's in IT", avg_tenure_years=1.2,
        leadership_signal=None, communication_score=60,
        current_location="Pune", notice_period_days=60,
    )
    missing_mand = CandidateSignal(
        skills=["Python", "Django", "MySQL"], relevant_experience=8,
        domain="B2B SaaS", education="Master's in CS", avg_tenure_years=4,
        leadership_signal="Managed engineering org", communication_score=95,
        current_location="Gurugram", notice_period_days=15,
    )

    for label, c in [("STRONG", strong), ("BORDERLINE", borderline), ("MISSING_MANDATORY", missing_mand)]:
        r = evaluate(job, c)
        print(f"\n=== {label} ===")
        print(json.dumps(r.to_dict(), indent=2))
