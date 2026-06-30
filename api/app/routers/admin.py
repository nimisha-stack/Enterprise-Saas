"""app/routers/admin.py — admin-only configuration surface."""
from __future__ import annotations
from typing import Optional
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.deps import CurrentUser, require_admin, get_db

router = APIRouter(prefix="/admin", tags=["admin"])


# ---- team ----------------------------------------------------------------
class UserIn(BaseModel):
    email: str
    full_name: str
    role: str = "recruiter"            # admin | recruiter | hiring_manager


@router.get("/users")
def list_users(user: CurrentUser = Depends(require_admin), db=Depends(get_db)):
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute("""SELECT id, email, full_name, role, is_active FROM users
                       WHERE organization_id=%s ORDER BY full_name""", (user.organization_id,))
        return [{"id": str(r[0]), "email": r[1], "full_name": r[2], "role": r[3], "is_active": r[4]}
                for r in cur.fetchall()]


@router.post("/users")
def add_user(body: UserIn, user: CurrentUser = Depends(require_admin), db=Depends(get_db)):
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute("""INSERT INTO users (organization_id, email, full_name, role)
                       VALUES (%s,%s,%s,%s) RETURNING id""",
                    (user.organization_id, body.email, body.full_name, body.role))
        return {"id": str(cur.fetchone()[0])}


class UserPatch(BaseModel):
    role: Optional[str] = None
    is_active: Optional[bool] = None


@router.patch("/users/{user_id}")
def patch_user(user_id: str, body: UserPatch,
               user: CurrentUser = Depends(require_admin), db=Depends(get_db)):
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute("""UPDATE users SET role=COALESCE(%s, role),
                       is_active=COALESCE(%s, is_active)
                       WHERE id=%s AND organization_id=%s""",
                    (body.role, body.is_active, user_id, user.organization_id))
    return {"id": user_id, "updated": True}


# ---- email templates -----------------------------------------------------
class TemplateIn(BaseModel):
    subject: str
    body_html: str


@router.get("/templates")
def list_templates(user: CurrentUser = Depends(require_admin), db=Depends(get_db)):
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute("""SELECT type, subject, body_html FROM email_templates
                       WHERE organization_id=%s AND is_active=true ORDER BY type""",
                    (user.organization_id,))
        return [{"type": r[0], "subject": r[1], "body_html": r[2]} for r in cur.fetchall()]


@router.put("/templates/{template_type}")
def upsert_template(template_type: str, body: TemplateIn,
                    user: CurrentUser = Depends(require_admin), db=Depends(get_db)):
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute("""INSERT INTO email_templates (organization_id, type, subject, body_html)
                       VALUES (%s,%s,%s,%s)
                       ON CONFLICT (organization_id, type, is_active)
                       DO UPDATE SET subject=EXCLUDED.subject, body_html=EXCLUDED.body_html,
                                     updated_at=now()""",
                    (user.organization_id, template_type, body.subject, body.body_html))
    return {"type": template_type, "saved": True}


# ---- scoring weights -----------------------------------------------------
class Weights(BaseModel):
    technical_skills: float = 30
    relevant_experience: float = 20
    domain_fit: float = 15
    education: float = 10
    career_stability: float = 10
    leadership: float = 5
    communication: float = 5
    location_notice: float = 5
    shortlist_threshold: float = 85
    review_threshold: float = 70


@router.get("/weights")
def get_weights(user: CurrentUser = Depends(require_admin), db=Depends(get_db)):
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute("""SELECT technical_skills, relevant_experience, domain_fit, education,
                       career_stability, leadership, communication, location_notice,
                       shortlist_threshold, review_threshold FROM scoring_weights
                       WHERE organization_id=%s AND is_default=true LIMIT 1""",
                    (user.organization_id,))
        r = cur.fetchone()
    if not r:
        return Weights().model_dump()
    keys = list(Weights.model_fields)
    return dict(zip(keys, [float(x) for x in r]))


@router.put("/weights")
def set_weights(body: Weights, user: CurrentUser = Depends(require_admin), db=Depends(get_db)):
    total = (body.technical_skills + body.relevant_experience + body.domain_fit + body.education
             + body.career_stability + body.leadership + body.communication + body.location_notice)
    if abs(total - 100) > 0.01:
        from fastapi import HTTPException
        raise HTTPException(400, f"component weights must sum to 100 (got {total})")
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute("""UPDATE scoring_weights SET technical_skills=%s, relevant_experience=%s,
                       domain_fit=%s, education=%s, career_stability=%s, leadership=%s,
                       communication=%s, location_notice=%s, shortlist_threshold=%s,
                       review_threshold=%s WHERE organization_id=%s AND is_default=true""",
                    (body.technical_skills, body.relevant_experience, body.domain_fit, body.education,
                     body.career_stability, body.leadership, body.communication, body.location_notice,
                     body.shortlist_threshold, body.review_threshold, user.organization_id))
    return {"saved": True, "total": total}


# ---- ATS integrations ----------------------------------------------------
class IntegrationIn(BaseModel):
    provider: str
    credentials: dict


@router.get("/integrations")
def list_integrations(user: CurrentUser = Depends(require_admin), db=Depends(get_db)):
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute("""SELECT id, provider, is_active, last_synced_at FROM ats_integrations
                       WHERE organization_id=%s ORDER BY created_at DESC""", (user.organization_id,))
        return [{"id": str(r[0]), "provider": r[1], "is_active": r[2],
                 "last_synced_at": r[3].isoformat() if r[3] else None} for r in cur.fetchall()]


@router.post("/integrations")
def add_integration(body: IntegrationIn, user: CurrentUser = Depends(require_admin), db=Depends(get_db)):
    import json
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute("""UPDATE ats_integrations SET is_active=false WHERE organization_id=%s""",
                    (user.organization_id,))
        cur.execute("""INSERT INTO ats_integrations (organization_id, provider, credentials, is_active)
                       VALUES (%s,%s,%s,true) RETURNING id""",
                    (user.organization_id, body.provider, json.dumps(body.credentials)))
        return {"id": str(cur.fetchone()[0]), "provider": body.provider}


# ---- automations ---------------------------------------------------------
class Automations(BaseModel):
    auto_shortlist_email: bool = True
    auto_rejection_email: bool = False
    auto_reminders: bool = True
    auto_schedule: bool = False


@router.get("/automations")
def get_automations(user: CurrentUser = Depends(require_admin), db=Depends(get_db)):
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute("""SELECT auto_shortlist_email, auto_rejection_email, auto_reminders, auto_schedule
                       FROM automation_settings WHERE organization_id=%s""", (user.organization_id,))
        r = cur.fetchone()
    return Automations(*(r)).model_dump() if r else Automations().model_dump()


@router.put("/automations")
def set_automations(body: Automations, user: CurrentUser = Depends(require_admin), db=Depends(get_db)):
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute("""INSERT INTO automation_settings (organization_id, auto_shortlist_email,
                       auto_rejection_email, auto_reminders, auto_schedule)
                       VALUES (%s,%s,%s,%s,%s)
                       ON CONFLICT (organization_id) DO UPDATE SET
                       auto_shortlist_email=EXCLUDED.auto_shortlist_email,
                       auto_rejection_email=EXCLUDED.auto_rejection_email,
                       auto_reminders=EXCLUDED.auto_reminders,
                       auto_schedule=EXCLUDED.auto_schedule, updated_at=now()""",
                    (user.organization_id, body.auto_shortlist_email, body.auto_rejection_email,
                     body.auto_reminders, body.auto_schedule))
    return {"saved": True}


# ---- AI audit log --------------------------------------------------------
@router.get("/audit")
def audit_log(limit: int = 100, user: CurrentUser = Depends(require_admin), db=Depends(get_db)):
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute("""SELECT action, model, prompt_version, output, created_at
                       FROM ai_audit_log WHERE organization_id=%s
                       ORDER BY created_at DESC LIMIT %s""", (user.organization_id, limit))
        return [{"action": r[0], "model": r[1], "prompt_version": r[2],
                 "output": r[3], "created_at": r[4].isoformat()} for r in cur.fetchall()]
