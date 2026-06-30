"""app/routers/screening.py — trigger and report screening runs."""
from __future__ import annotations
from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException

from app.deps import (CurrentUser, get_current_user, get_repo, get_llm,
                      get_ats_connector, get_db)
from app.services.screening import JobRecord, AutomationFlags, run_screening
from app.core.scoring_engine import Weights

router = APIRouter(prefix="/jobs/{job_id}", tags=["screening"])


def _load_job(db, org: str, job_id: str) -> JobRecord:
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute(
            """SELECT id, title, company_name, jd_raw, mandatory_skills, preferred_skills,
                      min_experience, education_req, locations, max_notice_days
               FROM jobs WHERE id=%s AND organization_id=%s""",
            (job_id, org),
        )
        r = cur.fetchone()
    if not r:
        raise HTTPException(404, "job not found")
    return JobRecord(
        id=str(r[0]), title=r[1], company_name=r[2], jd_text=r[3] or "",
        ats_job_external_id=str(r[0]),    # map to ATS id if stored separately
        mandatory_skills=r[4] or [], preferred_skills=r[5] or [],
        min_experience=r[6], education_req=r[7], locations=r[8] or [],
        max_notice_days=r[9],
    )


def _load_automation(db, org: str) -> AutomationFlags:
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute("""SELECT auto_shortlist_email, auto_rejection_email
                       FROM automation_settings WHERE organization_id=%s""", (org,))
        r = cur.fetchone()
    return AutomationFlags(*(r or (True, False)))


@router.post("/screen")
def trigger_screening(job_id: str, background: BackgroundTasks,
                      user: CurrentUser = Depends(get_current_user),
                      repo=Depends(get_repo), llm=Depends(get_llm),
                      connector=Depends(get_ats_connector), db=Depends(get_db)):
    """Kick off screening for every ATS candidate on this job. Runs in the
    background; poll GET /jobs/{id}/applications for results."""
    job = _load_job(db, user.organization_id, job_id)
    automation = _load_automation(db, user.organization_id)

    def _run():
        run_screening(job, connector, llm, repo, weights=Weights(), automation=automation)

    background.add_task(_run)
    return {"job_id": job_id, "status": "screening_started"}
