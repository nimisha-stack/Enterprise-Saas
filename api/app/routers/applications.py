"""app/routers/applications.py — list results, override decisions, NL copilot."""
from __future__ import annotations
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.deps import CurrentUser, get_current_user, get_llm, get_db
from app.core import prompts

router = APIRouter(tags=["applications"])


@router.get("/jobs/{job_id}/applications")
def list_applications(job_id: str, stage: Optional[str] = None,
                      min_score: Optional[float] = None, limit: int = 100,
                      user: CurrentUser = Depends(get_current_user), db=Depends(get_db)):
    clauses = ["a.organization_id=%s", "a.job_id=%s"]
    args: list = [user.organization_id, job_id]
    if stage:
        clauses.append("a.stage=%s"); args.append(stage)
    if min_score is not None:
        clauses.append("a.fit_score >= %s"); args.append(min_score)
    args.append(limit)
    sql = f"""SELECT a.id, c.full_name, a.fit_score, a.ai_decision,
                     COALESCE(a.recruiter_override::text, a.ai_decision::text) AS effective,
                     a.stage, a.strengths, a.weaknesses
              FROM applications a JOIN candidates c ON c.id = a.candidate_id
              WHERE {' AND '.join(clauses)}
              ORDER BY a.fit_score DESC NULLS LAST LIMIT %s"""
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute(sql, args)
        cols = [d[0] for d in cur.description]
        rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    return {"job_id": job_id, "count": len(rows), "applications": rows}


class Override(BaseModel):
    decision: str   # 'auto_shortlist' | 'recruiter_review' | 'reject'
    note: Optional[str] = None


@router.post("/applications/{application_id}/override")
def override_decision(application_id: str, body: Override,
                      user: CurrentUser = Depends(get_current_user), db=Depends(get_db)):
    """The recruiter is always in control: override the AI decision."""
    if body.decision not in ("auto_shortlist", "recruiter_review", "reject"):
        raise HTTPException(400, "invalid decision")
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute(
            """UPDATE applications SET recruiter_override=%s, overridden_by=%s,
                   overridden_at=now(), override_note=%s, updated_at=now()
               WHERE id=%s AND organization_id=%s RETURNING job_id""",
            (body.decision, user.id, body.note, application_id, user.organization_id),
        )
        if not cur.fetchone():
            raise HTTPException(404, "application not found")
        cur.execute(
            """INSERT INTO timeline_events (organization_id, application_id, event_type,
                   actor_type, actor_id, detail) VALUES (%s,%s,'override','recruiter',%s,%s)""",
            (user.organization_id, application_id, user.id,
             f'{{"decision":"{body.decision}"}}'),
        )
    return {"application_id": application_id, "override": body.decision}


@router.get("/applications/{application_id}/detail")
def application_detail(application_id: str,
                       user: CurrentUser = Depends(get_current_user), db=Depends(get_db)):
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute(
            """SELECT a.id, c.id, c.full_name, c.email, c.current_company, c.current_location,
                      c.resume_text, j.title, j.company_name, a.fit_score, a.ai_decision,
                      COALESCE(a.recruiter_override, a.ai_decision) AS effective,
                      a.recommendation, a.strengths, a.weaknesses,
                      sb.missing_mandatory, sb.technical_skills, sb.relevant_experience,
                      sb.domain_fit, sb.education, sb.career_stability, sb.leadership,
                      sb.communication, sb.location_notice
               FROM applications a
               JOIN candidates c ON c.id = a.candidate_id
               JOIN jobs j ON j.id = a.job_id
               LEFT JOIN score_breakdown sb ON sb.application_id = a.id
               WHERE a.id=%s AND a.organization_id=%s""",
            (application_id, user.organization_id),
        )
        r = cur.fetchone()
    if not r:
        raise HTTPException(404, "application not found")
    return {
        "application_id": r[0], "id": str(r[1]), "full_name": r[2], "email": r[3],
        "current_company": r[4], "current_location": r[5], "resume_text": r[6] or "",
        "job_title": r[7], "company_name": r[8], "fit_score": float(r[9] or 0),
        "ai_decision": r[10], "effective_decision": r[11], "recommendation": r[12] or "",
        "strengths": r[13] or [], "weaknesses": r[14] or [], "missing_mandatory": r[15] or [],
        "breakdown": {
            "technical_skills": float(r[16] or 0), "relevant_experience": float(r[17] or 0),
            "domain_fit": float(r[18] or 0), "education": float(r[19] or 0),
            "career_stability": float(r[20] or 0), "leadership": float(r[21] or 0),
            "communication": float(r[22] or 0), "location_notice": float(r[23] or 0),
        },
    }


@router.get("/applications/{application_id}/timeline")
def application_timeline(application_id: str,
                         user: CurrentUser = Depends(get_current_user), db=Depends(get_db)):
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute(
            """SELECT id, event_type, actor_type, detail, created_at FROM timeline_events
               WHERE application_id=%s AND organization_id=%s ORDER BY created_at""",
            (application_id, user.organization_id),
        )
        return [{"id": str(r[0]), "event_type": r[1], "actor_type": r[2],
                 "detail": r[3], "created_at": r[4].isoformat()} for r in cur.fetchall()]


class NoteIn(BaseModel):
    body: str


@router.get("/applications/{application_id}/notes")
def list_notes(application_id: str,
               user: CurrentUser = Depends(get_current_user), db=Depends(get_db)):
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute(
            """SELECT n.id, u.full_name, n.body, n.created_at FROM recruiter_notes n
               LEFT JOIN users u ON u.id = n.author_id
               WHERE n.application_id=%s AND n.organization_id=%s ORDER BY n.created_at DESC""",
            (application_id, user.organization_id),
        )
        return [{"id": str(r[0]), "author": r[1] or "Recruiter", "body": r[2],
                 "created_at": r[3].isoformat()} for r in cur.fetchall()]


@router.post("/applications/{application_id}/notes")
def add_note(application_id: str, body: NoteIn,
             user: CurrentUser = Depends(get_current_user), db=Depends(get_db)):
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute(
            """INSERT INTO recruiter_notes (organization_id, application_id, author_id, body)
               VALUES (%s,%s,%s,%s) RETURNING id, created_at""",
            (user.organization_id, application_id, user.id, body.body),
        )
        r = cur.fetchone()
    return {"id": str(r[0]), "author": user.email, "body": body.body, "created_at": r[1].isoformat()}


class CopilotQuery(BaseModel):
    question: str


@router.post("/jobs/{job_id}/copilot")
def copilot(job_id: str, body: CopilotQuery,
            user: CurrentUser = Depends(get_current_user),
            llm=Depends(get_llm), db=Depends(get_db)):
    """Natural language -> structured query plan -> executed filter over applications."""
    plan = llm.extract_json(prompts.COPILOT_SYSTEM, prompts.copilot_user(body.question, job_id))
    f = plan.get("filters", {})
    clauses = ["a.organization_id=%s", "a.job_id=%s"]
    args: list = [user.organization_id, job_id]
    if f.get("min_score") is not None:
        clauses.append("a.fit_score >= %s"); args.append(f["min_score"])
    if f.get("stage"):
        clauses.append("a.stage = %s"); args.append(f["stage"])
    if f.get("no_response"):
        clauses.append("""a.id IN (SELECT application_id FROM communications
                          WHERE status='sent' AND replied_at IS NULL)""")
    order = {"fit_score": "a.fit_score DESC", "applied_at": "a.created_at DESC"}.get(
        plan.get("order_by"), "a.fit_score DESC NULLS LAST")
    limit = int(plan.get("limit") or 50)
    sql = f"""SELECT a.id, c.full_name, a.fit_score, a.ai_decision, a.stage
              FROM applications a JOIN candidates c ON c.id=a.candidate_id
              WHERE {' AND '.join(clauses)} ORDER BY {order} LIMIT {limit}"""
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute(sql, args)
        cols = [d[0] for d in cur.description]
        rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    return {"understood": plan.get("explanation"), "intent": plan.get("intent"),
            "count": len(rows), "results": rows}
