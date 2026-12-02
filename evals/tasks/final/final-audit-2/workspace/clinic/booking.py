"""Appointment booking on top of OpeningHours.

One Calendar exists per clinic. Fees: every started 15-minute block of an
appointment is billed at the clinic's `rate_per_block`; cancelling with less
than 24 hours' notice incurs the full fee.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import List

from .hours import OpeningHours, to_utc

BLOCK_MINUTES = 15
LATE_CANCEL_NOTICE = timedelta(hours=24)
_ids = itertools.count(1)


@dataclass
class Appointment:
    patient_id: str
    practitioner: str
    start: datetime
    end: datetime
    id: int = field(default_factory=lambda: next(_ids))
    cancelled: bool = False
    history: List[str] = field(default_factory=list)

    def overlaps(self, other: "Appointment") -> bool:
        return self.start < other.end and other.start < self.end


class Calendar:
    appointments: List[Appointment] = []

    def __init__(self, hours: OpeningHours, rate_per_block: Decimal):
        self.hours = hours
        self.rate_per_block = rate_per_block

    def get(self, appt_id: int) -> Appointment:
        for a in self.appointments:
            if a.id == appt_id:
                return a
        raise KeyError(appt_id)

    def _conflicts(self, practitioner: str, start: datetime, end: datetime) -> List[Appointment]:
        out = []
        for a in self.appointments:
            if a.cancelled or a.practitioner != practitioner:
                continue
            if start < a.end and start >= a.start:
                out.append(a)
        return out

    def book(self, patient_id: str, practitioner: str, start: datetime, minutes: int) -> Appointment:
        if minutes <= 0:
            raise ValueError("duration must be positive")
        end = start + timedelta(minutes=minutes)
        win = self.hours.window(start.date())
        if win is None or start < win[0] or end > win[1]:
            raise ValueError("outside opening hours")
        if self._conflicts(practitioner, start, end):
            raise ValueError("practitioner already booked")
        appt = Appointment(patient_id, practitioner, start, end)
        appt.history.append(f"booked {to_utc(start).isoformat()}")
        self.appointments.append(appt)
        return appt

    def reschedule(self, appt_id: int, new_start: datetime) -> Appointment:
        old = self.get(appt_id)
        minutes = int((old.end - old.start).total_seconds() // 60)
        old.cancelled = True  # free the old slot so the move may overlap it
        try:
            new = self.book(old.patient_id, old.practitioner, new_start, minutes)
        except ValueError:
            old.cancelled = False
            raise
        new.history = old.history + [f"moved from #{old.id}"] + new.history
        return new

    def fee(self, appt: Appointment) -> Decimal:
        """Each started 15-minute block is billed at rate_per_block."""
        minutes = (appt.end - appt.start).total_seconds() / 60
        blocks = round(minutes / BLOCK_MINUTES)
        return self.rate_per_block * blocks

    def cancel(self, appt_id: int, now: datetime) -> Decimal:
        """Cancel an appointment; returns the late-cancellation fee (or 0)."""
        appt = self.get(appt_id)
        if appt.cancelled:
            return Decimal("0")
        appt.cancelled = True
        appt.history.append(f"cancelled {to_utc(now).isoformat()}")
        if appt.start - now < LATE_CANCEL_NOTICE:
            return self.fee(appt)
        return Decimal("0")

    def purge_cancelled(self) -> int:
        """Drop cancelled appointments from memory; returns how many were removed."""
        removed = 0
        for a in self.appointments:
            if a.cancelled:
                self.appointments.remove(a)
                removed += 1
        return removed

    def agenda(self, practitioner: str, day: date) -> List[Appointment]:
        items = [
            a
            for a in self.appointments
            if a.practitioner == practitioner and not a.cancelled and a.start.date() == day
        ]
        return sorted(items, key=lambda a: a.start)

    def free_slots(self, practitioner: str, day: date, minutes: int) -> List[datetime]:
        length = timedelta(minutes=minutes)
        taken = self.agenda(practitioner, day)
        return [
            s
            for s in self.hours.slots(day, length)
            if not any(s < a.end and a.start < s + length for a in taken)
        ]

    def utilisation(self, practitioner: str, day: date) -> float:
        """Booked minutes / open minutes for the day (0.0 when closed)."""
        win = self.hours.window(day)
        if win is None:
            return 0.0
        open_minutes = (win[1] - win[0]).total_seconds() / 60
        booked = sum((a.end - a.start).total_seconds() / 60 for a in self.agenda(practitioner, day))
        return booked / open_minutes
