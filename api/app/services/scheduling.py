"""
app/services/scheduling.py — turn candidate availability + interviewer windows
into a booked interview.

Flow: candidate replies with 2-3 slots -> stored as interview_slots -> auto_schedule
finds the first candidate slot that fits inside an interviewer availability window
for the required duration -> creates the interview, marks the slot, advances the
ATS stage, and queues a confirmation email.
"""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol, Optional

from app.services.calendar_utils import slots_overlap


@dataclass
class TimeWindow:
    start: datetime
    end: datetime

    def contains(self, s: datetime, e: datetime) -> bool:
        return self.start <= s and e <= self.end


@dataclass
class CandidateSlot:
    id: str
    start: datetime
    end: datetime


@dataclass
class BookedInterview:
    interview_id: str
    slot_id: str
    interviewer_id: str
    starts_at: datetime
    ends_at: datetime


class SchedulingRepo(Protocol):
    def create_interview(self, application_id: str, interviewer_id: str,
                         starts_at: datetime, duration_minutes: int,
                         location_or_link: str) -> str: ...
    def mark_slot_selected(self, slot_id: str) -> None: ...
    def queue_email(self, application_id: str, comm_type: str, variables: dict) -> None: ...
    def add_timeline(self, application_id: str, event_type: str, actor_type: str,
                     detail: dict) -> None: ...


def find_match(candidate_slots: list[CandidateSlot],
               interviewer_windows: list[TimeWindow],
               duration_minutes: int) -> Optional[tuple[CandidateSlot, TimeWindow]]:
    """First candidate slot (in candidate's stated preference order) that fits a
    full `duration_minutes` block inside any interviewer window."""
    need = timedelta(minutes=duration_minutes)
    for slot in candidate_slots:
        if slot.end - slot.start < need:
            continue
        for win in interviewer_windows:
            # the interview occupies [slot.start, slot.start + duration]
            iv_end = slot.start + need
            if win.contains(slot.start, iv_end) and slots_overlap(
                    slot.start, iv_end, win.start, win.end):
                return slot, win
    return None


def auto_schedule(application_id: str, candidate_name: str, job_title: str,
                  company_name: str, candidate_email: str,
                  candidate_slots: list[CandidateSlot],
                  interviewer_id: str, interviewer_windows: list[TimeWindow],
                  repo: SchedulingRepo, duration_minutes: int = 45,
                  location_or_link: str = "Google Meet link to follow",
                  connector=None, ats_candidate_id: str = "",
                  ats_job_id: str = "") -> Optional[BookedInterview]:
    match = find_match(candidate_slots, interviewer_windows, duration_minutes)
    if not match:
        return None
    slot, _ = match
    ends_at = slot.start + timedelta(minutes=duration_minutes)

    interview_id = repo.create_interview(application_id, interviewer_id, slot.start,
                                         duration_minutes, location_or_link)
    repo.mark_slot_selected(slot.id)

    if connector is not None:
        connector.update_status(ats_candidate_id, ats_job_id, "interview_scheduled")

    repo.queue_email(application_id, "interview_confirmation", {
        "candidate_name": candidate_name, "job_title": job_title,
        "company_name": company_name, "to_email": candidate_email,
        "interview_time": slot.start.strftime("%a %d %b %Y, %I:%M %p"),
        "location_or_link": location_or_link,
    })
    repo.add_timeline(application_id, "interview_scheduled", "ai",
                      {"interview_id": interview_id, "starts_at": slot.start.isoformat()})

    return BookedInterview(interview_id, slot.id, interviewer_id, slot.start, ends_at)
