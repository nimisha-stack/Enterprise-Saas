"""app/routers/jobs.py — create hiring requirements; AI-parse the JD."""
from __future__ import annotations
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.deps import CurrentUser, get_current_user, get_repo, get_llm, get_db
from app.core import prompts

router = APIRouter(prefix="/jobs", tags=["jobs"])


class JobCreate(BaseModel):
    title: str
    company_name: str
    jd_text: str
    ats_job_external_id: Optional[str] = None
    hiring_manager_id: Optional[str] = None


class HiringParams(BaseModel):
    mandatory_skills: list[str] = []
    preferred_skills: list[str] = []
    min_experience: Optional[float] = None
    max_experience: Optional[float] = None
    education_req: Optional[str] = None
    budget_min: Optional[float] = None
    budget_max: Optional[float] = None
    locations: list[str] = []
    max_notice_days: Optional[int] = None
    domain: Optional[str] = None
    rejection_criteria: list[str] = []


@router.post("")
def create_job(body: JobCreate, user: CurrentUser = Depends(get_current_user),
               llm=Depends(get_llm), db=Depends(get_db)):
    """Create a job and AI-extract structured hiring parameters from the JD.
    The recruiter reviews/edits the returned params before screening."""
    parsed = llm.extract_json(prompts.JD_PARSE_SYSTEM, prompts.jd_parse_user(body.jd_text))
    params = HiringParams(**{k: v for k, v in parsed.items()
                             if k in HiringParams.model_fields})
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute(
            """INSERT INTO jobs (organization_id, created_by, hiring_manager_id, title,
                   company_name, jd_raw, status, mandatory_skills, preferred_skills,
                   min_experience, max_experience, education_req, budget_min, budget_max,
                   locations, max_notice_days, rejection_criteria)
               VALUES (%s,%s,%s,%s,%s,%s,'draft',%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
               RETURNING id""",
            (user.organization_id, user.id, body.hiring_manager_id, body.title,
             body.company_name, body.jd_text, params.mandatory_skills, params.preferred_skills,
             params.min_experience, params.max_experience, params.education_req,
             params.budget_min, params.budget_max, params.locations,
             params.max_notice_days, params.rejection_criteria),
        )
        job_id = str(cur.fetchone()[0])
    return {"id": job_id, "title": body.title, "parsed_params": params,
            "note": "Review and PATCH params, then POST /jobs/{id}/screen."}


@router.post("/parse")
def parse_only(body: JobCreate, user: CurrentUser = Depends(get_current_user),
               llm=Depends(get_llm)):
    """Parse a JD into structured params WITHOUT creating a job (for the new-job UI)."""
    parsed = llm.extract_json(prompts.JD_PARSE_SYSTEM, prompts.jd_parse_user(body.jd_text))
    params = HiringParams(**{k: v for k, v in parsed.items() if k in HiringParams.model_fields})
    return {"parsed_params": params}


@router.get("")
def list_jobs(user: CurrentUser = Depends(get_current_user), db=Depends(get_db)):
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute(
            """SELECT j.id, j.title, j.company_name, j.status,
                      EXTRACT(DAY FROM now() - j.created_at)::int AS opened_days_ago,
                      count(a.id) AS candidates,
                      count(*) FILTER (WHERE a.stage='shortlisted') AS shortlisted,
                      count(*) FILTER (WHERE c.status='sent' AND c.replied_at IS NULL) AS awaiting
               FROM jobs j
               LEFT JOIN applications a ON a.job_id = j.id
               LEFT JOIN communications c ON c.application_id = a.id
               WHERE j.organization_id = %s
               GROUP BY j.id ORDER BY j.created_at DESC""",
            (user.organization_id,),
        )
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]


@router.get("/{job_id}")
def get_job(job_id: str, user: CurrentUser = Depends(get_current_user), db=Depends(get_db)):
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute(
            """SELECT id, title, company_name, status, jd_raw, mandatory_skills,
                      preferred_skills, min_experience, education_req, locations,
                      max_notice_days, budget_min, budget_max
               FROM jobs WHERE id=%s AND organization_id=%s""",
            (job_id, user.organization_id),
        )
        r = cur.fetchone()
    if not r:
        raise HTTPException(404, "job not found")
    cols = ["id", "title", "company_name", "status", "jd_text", "mandatory_skills",
            "preferred_skills", "min_experience", "education_req", "locations",
            "max_notice_days", "budget_min", "budget_max"]
    return dict(zip(cols, r))


@router.patch("/{job_id}")
def update_params(job_id: str, params: HiringParams,
                  user: CurrentUser = Depends(get_current_user), db=Depends(get_db)):
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute(
            """UPDATE jobs SET mandatory_skills=%s, preferred_skills=%s, min_experience=%s,
                   max_experience=%s, education_req=%s, budget_min=%s, budget_max=%s,
                   locations=%s, max_notice_days=%s, rejection_criteria=%s,
                   status='open', updated_at=now()
               WHERE id=%s AND organization_id=%s""",
            (params.mandatory_skills, params.preferred_skills, params.min_experience,
             params.max_experience, params.education_req, params.budget_min,
             params.budget_max, params.locations, params.max_notice_days,
             params.rejection_criteria, job_id, user.organization_id),
        )
    return {"id": job_id, "status": "open", "params": params}
