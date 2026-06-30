"""app/routers/interviews.py — candidate availability + auto-scheduling."""
from __future__ import annotations
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.deps import CurrentUser, get_current_user, get_db
from app.services.scheduling import (CandidateSlot, TimeWindow, auto_schedule)

router = APIRouter(tags=["interviews"])


class Slot(BaseModel):
    start: datetime
    end: datetime


class Availability(BaseModel):
    slots: list[Slot]


@router.post("/applications/{application_id}/availability")
def submit_availability(application_id: str, body: Availability,
                        user: CurrentUser = Depends(get_current_user), db=Depends(get_db)):
    if not body.slots:
        raise HTTPException(400, "at least one slot required")
    with db.pool.connection() as conn, conn.cursor() as cur:
        for s in body.slots:
            cur.execute(
                """INSERT INTO interview_slots (application_id, proposed_by, starts_at, ends_at)
                   VALUES (%s,'candidate',%s,%s)""",
                (application_id, s.start, s.end),
            )
        cur.execute(
            """INSERT INTO timeline_events (organization_id, application_id, event_type,
                   actor_type, detail) VALUES (%s,%s,'availability_submitted','candidate','{}')""",
            (user.organization_id, application_id),
        )
    return {"application_id": application_id, "slots_received": len(body.slots)}


class ScheduleRequest(BaseModel):
    interviewer_id: str
    interviewer_windows: list[Slot]
    duration_minutes: int = 45
    location_or_link: str = "Google Meet link to follow"


@router.post("/applications/{application_id}/schedule")
def schedule_interview(application_id: str, body: ScheduleRequest,
                       user: CurrentUser = Depends(get_current_user), db=Depends(get_db)):
    """Match the candidate's submitted slots against the interviewer's windows and book."""
    from app.routers._schedule_repo import PgSchedulingRepo   # thin repo, see below
    with db.pool.connection() as conn, conn.cursor() as cur:
        cur.execute(
            """SELECT s.id, s.starts_at, s.ends_at FROM interview_slots s
               WHERE s.application_id=%s AND s.proposed_by='candidate' AND NOT s.is_selected
               ORDER BY s.starts_at""",
            (application_id,),
        )
        cand_slots = [CandidateSlot(str(r[0]), r[1], r[2]) for r in cur.fetchall()]
        cur.execute(
            """SELECT c.full_name, c.email, j.title, j.company_name
               FROM applications a JOIN candidates c ON c.id=a.candidate_id
               JOIN jobs j ON j.id=a.job_id WHERE a.id=%s AND a.organization_id=%s""",
            (application_id, user.organization_id),
        )
        info = cur.fetchone()
    if not info:
        raise HTTPException(404, "application not found")
    if not cand_slots:
        raise HTTPException(409, "no candidate availability on file")

    windows = [TimeWindow(w.start, w.end) for w in body.interviewer_windows]
    repo = PgSchedulingRepo(db, user.organization_id)
    booked = auto_schedule(
        application_id, info[0], info[2], info[3], info[1] or "",
        cand_slots, body.interviewer_id, windows, repo,
        duration_minutes=body.duration_minutes, location_or_link=body.location_or_link,
    )
    if not booked:
        raise HTTPException(409, "no candidate slot fits the interviewer's availability")
    return {"application_id": application_id, "interview_id": booked.interview_id,
            "starts_at": booked.starts_at.isoformat()}
