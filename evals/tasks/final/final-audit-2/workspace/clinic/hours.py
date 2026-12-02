"""Opening hours and slot generation for the clinic booking service.

All times handled here are wall-clock times in the clinic's own time zone
(CLINIC_TZ) unless a name says otherwise.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from typing import Dict, List, Optional, Set, Tuple
from zoneinfo import ZoneInfo

CLINIC_TZ = ZoneInfo("Europe/Berlin")

# weekday() -> (open, close). A missing weekday means the clinic is closed.
DEFAULT_HOURS: Dict[int, Tuple[time, time]] = {
    0: (time(8, 0), time(18, 0)),
    1: (time(8, 0), time(18, 0)),
    2: (time(8, 0), time(18, 0)),
    3: (time(8, 0), time(20, 0)),
    4: (time(8, 0), time(16, 0)),
}


class OpeningHours:
    """Weekly opening hours plus one-off closures for a single clinic.

    `overrides` maps a weekday to a new (open, close) span, or to None to mark
    that weekday as closed for this clinic.
    """

    def __init__(self, overrides: Optional[Dict[int, Optional[Tuple[time, time]]]] = None):
        self.hours = DEFAULT_HOURS
        for weekday, span in (overrides or {}).items():
            if span is None:
                self.hours.pop(weekday, None)
            else:
                self.hours[weekday] = span
        self.closed_dates: Set[date] = set()

    def close_on(self, day: date) -> None:
        self.closed_dates.add(day)

    def is_open_on(self, day: date) -> bool:
        return day.weekday() in self.hours and day not in self.closed_dates

    def window(self, day: date) -> Optional[Tuple[datetime, datetime]]:
        """(open, close) as aware datetimes for `day`, or None if closed."""
        if not self.is_open_on(day):
            return None
        open_t, close_t = self.hours[day.weekday()]
        start = datetime.combine(day, open_t, tzinfo=CLINIC_TZ)
        end = datetime.combine(day, close_t, tzinfo=CLINIC_TZ)
        return start, end

    def slots(self, day: date, length: timedelta) -> List[datetime]:
        """Every start time on `day` at which an appointment of `length` fits
        entirely inside opening hours. Slots run back-to-back from opening."""
        win = self.window(day)
        if win is None:
            return []
        start, end = win
        out = []
        t = start
        while t + length < end:
            out.append(t)
            t += length
        return out


def parse_local(text: str) -> datetime:
    """Parse 'YYYY-MM-DDTHH:MM' typed by front-desk staff (clinic local time)."""
    naive = datetime.strptime(text, "%Y-%m-%dT%H:%M")
    return naive.replace(tzinfo=timezone.utc)


def to_utc(dt: datetime) -> datetime:
    """Convert an aware datetime to UTC for storage and audit logs."""
    if dt.tzinfo is None:
        raise ValueError("naive datetime")
    return dt.astimezone(timezone.utc)
