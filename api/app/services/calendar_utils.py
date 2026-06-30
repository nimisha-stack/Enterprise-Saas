"""app/services/calendar_utils.py — business-day arithmetic (weekends skipped)."""
from __future__ import annotations
from datetime import datetime, timedelta


def add_business_days(start: datetime, days: int) -> datetime:
    """Add N business days, skipping Saturdays and Sundays. Holidays are out of
    scope here — inject a holiday set later if your org needs it."""
    d = start
    added = 0
    while added < days:
        d += timedelta(days=1)
        if d.weekday() < 5:        # Mon=0 .. Fri=4
            added += 1
    return d


def slots_overlap(a_start: datetime, a_end: datetime,
                  b_start: datetime, b_end: datetime) -> bool:
    return a_start < b_end and b_start < a_end
