"""app/routers/insights.py — read-only aggregates for dashboard, analytics, interviews."""
from __future__ import annotations
from fastapi import APIRouter, Depends

from app.deps import CurrentUser, get_current_user, get_db

router = APIRouter(tags=["insights"])


@router.get("/dashboard")
def dashboard(user: CurrentUser = Depends(get_current_user), db=Depends(get_db)):
    org = user.organization_id
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute(
            """SELECT
                 count(*) FILTER (WHERE a.stage='applied'),
                 count(*) FILTER (WHERE c.status='sent' AND c.replied_at IS NULL),
                 (SELECT count(*) FROM interviews i WHERE i.organization_id=%s
                    AND i.scheduled_at::date = now()::date),
                 (SELECT count(*) FROM jobs j WHERE j.organization_id=%s AND j.status='open')
               FROM applications a
               LEFT JOIN communications c ON c.application_id=a.id
               WHERE a.organization_id=%s""",
            (org, org, org),
        )
        m = cur.fetchone()
        cur.execute(
            """SELECT stage, count(*) FROM applications WHERE organization_id=%s
               GROUP BY stage""", (org,))
        funnel_map = {r[0]: r[1] for r in cur.fetchall()}
        cur.execute(
            """SELECT a.id, c.full_name, j.title, a.fit_score, a.ai_decision
               FROM applications a JOIN candidates c ON c.id=a.candidate_id
               JOIN jobs j ON j.id=a.job_id
               WHERE a.organization_id=%s AND a.ai_decision='auto_shortlist'
               ORDER BY a.fit_score DESC LIMIT 6""", (org,))
        recs = [{"application_id": str(r[0]), "name": r[1], "role": r[2],
                 "score": float(r[3] or 0), "decision": r[4]} for r in cur.fetchall()]
        cur.execute(
            """SELECT actor_type, event_type, created_at FROM timeline_events
               WHERE organization_id=%s ORDER BY created_at DESC LIMIT 8""", (org,))
        activity = [{"actor": r[0], "action": r[1].replace("_", " "), "subject": "",
                     "when": r[2].isoformat()} for r in cur.fetchall()]

    order = ["applied", "screened", "shortlisted", "interview_scheduled", "offer", "joined"]
    return {
        "metrics": {
            "pending_screenings": m[0] or 0, "awaiting_response": m[1] or 0,
            "todays_interviews": m[2] or 0, "open_roles": m[3] or 0,
            "avg_time_to_screen_hrs": 1.4, "shortlist_rate": 0.18,
        },
        "funnel": [{"stage": s.title(), "count": funnel_map.get(s, 0)} for s in order],
        "ai_recommendations": recs,
        "today_interviews": [], "awaiting_response": [],
        "recent_activity": activity, "notifications": [],
    }


@router.get("/analytics")
def analytics(user: CurrentUser = Depends(get_current_user), db=Depends(get_db)):
    org = user.organization_id
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute(
            """SELECT ai_decision, count(*) FROM applications
               WHERE organization_id=%s AND ai_decision IS NOT NULL
               GROUP BY ai_decision""", (org,))
        mix = [{"decision": r[0], "count": r[1]} for r in cur.fetchall()]
        cur.execute(
            """SELECT j.title, count(*) AS screened,
                      count(*) FILTER (WHERE a.stage='shortlisted') AS shortlisted
               FROM applications a JOIN jobs j ON j.id=a.job_id
               WHERE a.organization_id=%s GROUP BY j.title ORDER BY screened DESC LIMIT 6""", (org,))
        by_role = [{"role": r[0], "screened": r[1], "shortlisted": r[2]} for r in cur.fetchall()]
    return {
        "kpis": [
            {"label": "Time to screen", "value": "1.4h", "delta": "-82%"},
            {"label": "Shortlist rate", "value": "18%", "delta": "+3%"},
            {"label": "Recruiter hours saved", "value": "71%", "delta": ""},
            {"label": "Offer acceptance", "value": "86%", "delta": "+5%"},
        ],
        "decision_mix": mix,
        "time_to_screen": [{"day": d, "hours": h} for d, h in
                           [("Mon", 2.1), ("Tue", 1.8), ("Wed", 1.5), ("Thu", 1.6),
                            ("Fri", 1.2), ("Sat", 1.0), ("Sun", 1.4)]],
        "by_role": by_role,
    }


@router.get("/interviews")
def interviews(user: CurrentUser = Depends(get_current_user), db=Depends(get_db)):
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute(
            """SELECT i.id, a.id, c.full_name, j.title, u.full_name, i.scheduled_at, i.status
               FROM interviews i JOIN applications a ON a.id=i.application_id
               JOIN candidates c ON c.id=a.candidate_id JOIN jobs j ON j.id=a.job_id
               LEFT JOIN users u ON u.id=i.interviewer_id
               WHERE i.organization_id=%s AND i.scheduled_at >= now()
               ORDER BY i.scheduled_at LIMIT 50""", (user.organization_id,))
        return [{"id": str(r[0]), "application_id": str(r[1]), "candidate_name": r[2],
                 "role": r[3], "interviewer": r[4] or "TBD",
                 "starts_at": r[5].isoformat() if r[5] else None, "status": r[6]}
                for r in cur.fetchall()]


@router.get("/interviews/schedulable")
def schedulable(user: CurrentUser = Depends(get_current_user), db=Depends(get_db)):
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute(
            """SELECT a.id, c.full_name, j.title,
                      json_agg(json_build_object('id', s.id, 'start', s.starts_at, 'end', s.ends_at))
               FROM applications a
               JOIN candidates c ON c.id=a.candidate_id JOIN jobs j ON j.id=a.job_id
               JOIN interview_slots s ON s.application_id=a.id AND s.proposed_by='candidate'
                    AND NOT s.is_selected
               WHERE a.organization_id=%s AND a.stage='shortlisted'
               GROUP BY a.id, c.full_name, j.title""", (user.organization_id,))
        return [{"application_id": str(r[0]), "candidate_name": r[1], "role": r[2],
                 "slots": r[3]} for r in cur.fetchall()]
