"""Per-room booking calendar.

A booking covers the time range [start, end): it starts at `start` and the
room is free again at `end`.
"""

from __future__ import annotations

from dataclasses import dataclass

from rooms.timeutil import format_time, parse_time


class BookingConflict(Exception):
    """Raised when a new booking collides with an existing one."""


@dataclass(frozen=True)
class Booking:
    room: str
    start: int
    end: int
    owner: str

    def describe(self) -> str:
        return f"{self.room} {format_time(self.start)}-{format_time(self.end)} ({self.owner})"


def overlaps(a_start: int, a_end: int, b_start: int, b_end: int) -> bool:
    """True when the two time ranges share any time."""
    return a_start <= b_end and b_start <= a_end


class RoomCalendar:
    def __init__(self) -> None:
        self._bookings: dict[str, list[Booking]] = {}

    def bookings(self, room: str) -> list[Booking]:
        return sorted(self._bookings.get(room, []), key=lambda b: b.start)

    def is_free(self, room: str, start: str, end: str) -> bool:
        s, e = parse_time(start), parse_time(end)
        return not any(overlaps(s, e, b.start, b.end) for b in self._bookings.get(room, []))

    def book(self, room: str, start: str, end: str, owner: str) -> Booking:
        s, e = parse_time(start), parse_time(end)
        if e <= s:
            raise ValueError("booking must end after it starts")
        for existing in self._bookings.get(room, []):
            if overlaps(s, e, existing.start, existing.end):
                raise BookingConflict(f"clashes with {existing.describe()}")
        booking = Booking(room, s, e, owner)
        self._bookings.setdefault(room, []).append(booking)
        return booking

    def cancel(self, booking: Booking) -> None:
        self._bookings.get(booking.room, []).remove(booking)

    def free_slots(self, room: str, day_start: str, day_end: str, length: int) -> list[str]:
        """Start times (on a `length`-minute grid) where a slot of `length` fits."""
        s, e = parse_time(day_start), parse_time(day_end)
        slots = []
        for t in range(s, e - length + 1, length):
            if not any(overlaps(t, t + length, b.start, b.end)
                       for b in self._bookings.get(room, [])):
                slots.append(format_time(t))
        return slots
