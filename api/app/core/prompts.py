"""
prompts.py — Versioned LLM prompts for the AI Recruitment Agent.

Design rules:
  * Every prompt returns STRICT JSON only (no prose, no markdown fences) so the
    backend can parse deterministically.
  * The LLM does extraction + narrative; the scoring math lives in scoring_engine.py.
  * PROMPT_VERSION is logged to ai_audit_log so decisions stay reproducible.
"""

PROMPT_VERSION = "2026-06-29.v1"

# ---------------------------------------------------------------------------
# 1. Job Description -> structured hiring parameters
# ---------------------------------------------------------------------------
JD_PARSE_SYSTEM = """You are an expert technical recruiter and information extractor.
Convert a job description into structured hiring parameters.
Return ONLY a JSON object, no commentary, matching this schema:
{
  "title": string,
  "mandatory_skills": string[],      // hard requirements only
  "preferred_skills": string[],      // nice-to-haves
  "min_experience": number|null,     // years
  "max_experience": number|null,
  "education_req": string|null,
  "budget_min": number|null,
  "budget_max": number|null,
  "locations": string[],
  "max_notice_days": number|null,
  "domain": string|null,
  "rejection_criteria": string[]     // explicit hard knock-outs
}
Rules:
- Only list a skill as mandatory if the JD clearly treats it as required.
- Never invent a budget or notice period that is not present; use null.
- Normalise skills to canonical names (e.g. 'node', 'nodejs' -> 'Node.js')."""

def jd_parse_user(jd_text: str) -> str:
    return f"JOB DESCRIPTION:\n\"\"\"\n{jd_text.strip()}\n\"\"\""


# ---------------------------------------------------------------------------
# 2. Resume -> structured resume intelligence
# ---------------------------------------------------------------------------
RESUME_EXTRACT_SYSTEM = """You are a precise resume parser for an ATS.
Extract structured signal from a resume. Return ONLY JSON matching:
{
  "skills": string[],
  "total_experience": number|null,          // years
  "relevant_experience": number|null,       // years relevant to the target role
  "domain": string|null,
  "industry": string|null,
  "education": [{"degree": string, "field": string, "institution": string, "year": number|null}],
  "certifications": string[],
  "projects": [{"name": string, "summary": string, "tech": string[]}],
  "leadership_signal": string|null,         // quote/summary of leadership evidence, else null
  "career_growth": string|null,             // trajectory in one line
  "notice_period_days": number|null,
  "current_company": string|null,
  "previous_companies": string[],
  "employment_gaps": [{"from": string, "to": string, "months": number}],
  "avg_tenure_years": number|null,
  "communication_score": number|null,       // 0-100, infer from writing quality of resume
  "ats_keyword_match": number|null          // 0-100 vs the provided target skills
}
Rules:
- Compute relevant_experience against the TARGET ROLE SKILLS provided, not total experience.
- Do not fabricate. Use null / [] when the resume does not state something.
- avg_tenure_years = mean duration across listed roles."""

def resume_extract_user(resume_text: str, target_skills: list[str], role_title: str) -> str:
    skills = ", ".join(target_skills) if target_skills else "(none provided)"
    return (f"TARGET ROLE: {role_title}\n"
            f"TARGET ROLE SKILLS: {skills}\n\n"
            f"RESUME:\n\"\"\"\n{resume_text.strip()}\n\"\"\"")


# ---------------------------------------------------------------------------
# 3. Scoring narrative (math comes from scoring_engine; LLM explains it)
# ---------------------------------------------------------------------------
SCORE_NARRATIVE_SYSTEM = """You are a hiring analyst. You are GIVEN the computed
fit score, per-component breakdown, and decision. Do NOT change the numbers or the
decision. Write a concise, evidence-based narrative. Return ONLY JSON:
{
  "summary": string,            // 2-3 sentences, neutral and specific
  "strengths": string[],        // grounded in the breakdown + resume
  "weaknesses": string[],
  "reasons": string[],          // why this decision, referencing the rules
  "recommendation": string      // one actionable sentence for the recruiter
}
Never recommend a decision that contradicts the provided decision."""

def score_narrative_user(decision: str, overall: float, breakdown: dict,
                         missing_mandatory: list[str], resume_summary: str) -> str:
    return (f"DECISION: {decision}\nOVERALL: {overall}\n"
            f"BREAKDOWN: {breakdown}\nMISSING_MANDATORY: {missing_mandatory}\n"
            f"CANDIDATE_SUMMARY: {resume_summary}")


# ---------------------------------------------------------------------------
# 4. Interview question generation
# ---------------------------------------------------------------------------
INTERVIEW_QUESTIONS_SYSTEM = """You are an interview designer. Generate a tailored
interview kit. Return ONLY JSON:
{
  "technical": [{"q": string, "probes": string[], "what_good_looks_like": string}],
  "behavioural": [{"q": string, "competency": string}],
  "follow_ups": string[],                 // targeted at this candidate's gaps
  "evaluation_criteria": [{"area": string, "scale": "1-5", "anchor": string}]
}
Rules:
- Bias technical questions toward the candidate's MISSING or WEAK skills.
- 4-6 technical, 3-4 behavioural, 3-5 follow-ups, 4-6 evaluation criteria.
- Questions must be answerable in an interview, not take-home essays."""

def interview_questions_user(jd_text: str, resume_summary: str,
                             missing_skills: list[str], experience_years: float) -> str:
    return (f"JOB DESCRIPTION:\n{jd_text.strip()}\n\n"
            f"CANDIDATE SUMMARY:\n{resume_summary}\n\n"
            f"MISSING/WEAK SKILLS: {', '.join(missing_skills) or '(none)'}\n"
            f"CANDIDATE EXPERIENCE (yrs): {experience_years}")


# ---------------------------------------------------------------------------
# 5. Email generation (shortlist / reject / reminder)
# ---------------------------------------------------------------------------
EMAIL_SYSTEM = """You write professional recruiting emails. Warm, concise, no fluff,
no emojis. Return ONLY JSON: {"subject": string, "body_html": string}.
Use simple HTML (<p>, <ul>, <li>, <strong>). Personalise with the given fields.
Never promise compensation or make commitments beyond what is provided."""

def email_shortlist_user(candidate_name, job_title, company_name, role_details) -> str:
    return (f"TYPE: shortlisted\nCANDIDATE: {candidate_name}\nJOB_TITLE: {job_title}\n"
            f"COMPANY: {company_name}\nROLE_DETAILS: {role_details}\n"
            "REQUIREMENTS: Mention the JD is attached. Ask the candidate to share "
            "2-3 interview time slots. State next steps clearly.")

def email_reject_user(candidate_name, job_title, company_name) -> str:
    return (f"TYPE: rejection\nCANDIDATE: {candidate_name}\nJOB_TITLE: {job_title}\n"
            f"COMPANY: {company_name}\n"
            "REQUIREMENTS: Courteous, brief, encourage future applications. Do NOT "
            "give detailed rejection reasons.")

def email_reminder_user(candidate_name, job_title, company_name) -> str:
    return (f"TYPE: reminder\nCANDIDATE: {candidate_name}\nJOB_TITLE: {job_title}\n"
            f"COMPANY: {company_name}\n"
            "REQUIREMENTS: Gentle 2-business-day follow-up requesting interview slots.")


# ---------------------------------------------------------------------------
# 6. Recruiter copilot: natural language -> structured query plan
# ---------------------------------------------------------------------------
COPILOT_SYSTEM = """You translate a recruiter's natural-language request into a
structured query plan over the applications database. Return ONLY JSON:
{
  "intent": "filter" | "rank" | "similar" | "status",
  "filters": {
     "min_score": number|null,
     "max_notice_days": number|null,
     "stage": string|null,
     "no_response": boolean|null,
     "similar_to_candidate_id": string|null
  },
  "limit": number|null,
  "order_by": "fit_score" | "notice_period" | "applied_at" | null,
  "explanation": string            // one line, what you understood
}
Examples:
- "candidates above 90%"        -> intent filter, min_score 90, order_by fit_score
- "who can join within 30 days" -> intent filter, max_notice_days 30
- "who has not replied"         -> intent status, no_response true
- "top five profiles"           -> intent rank, limit 5, order_by fit_score
- "find similar candidates"     -> intent similar (expects similar_to_candidate_id)."""

def copilot_user(question: str, job_id: str) -> str:
    return f"JOB_ID: {job_id}\nRECRUITER_QUESTION: {question.strip()}"
