"""Clock-time helpers for timesheet lines."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

MINUTES_PER_HOUR = 60


class ClockError(ValueError):
    """A clock time on a timesheet line could not be read."""


def parse_clock(text: str) -> time:
    """Read a 24-hour "HH:MM" clock time. "24:00" is not accepted."""
    parts = text.strip().split(":")
    if len(parts) != 2 or not all(p.isdigit() for p in parts):
        raise ClockError(f"not a clock time: {text!r}")
    hours, minutes = int(parts[0]), int(parts[1])
    if not (0 <= hours < 24 and 0 <= minutes < MINUTES_PER_HOUR):
        raise ClockError(f"clock time out of range: {text!r}")
    return time(hours, minutes)


def shift_window(day: date, start: time, end: time) -> tuple[datetime, datetime]:
    """The start and end moments of a shift written on `day`.

    The shift starts on `day` at `start`. When `end` is not later than
    `start`, the shift runs past midnight and ends on the following day.
    """
    begin = datetime.combine(day, start)
    finish = datetime.combine(day, end)
    if finish <= begin:
        begin -= timedelta(days=1)
    return begin, finish


def overlaps(a: tuple[datetime, datetime], b: tuple[datetime, datetime]) -> bool:
    """True when two [start, end) windows share any moment. Touching is fine."""
    return a[0] < b[1] and b[0] < a[1]


def format_minutes(minutes: int) -> str:
    """Render a duration as "H:MM", e.g. 485 -> "8:05" and -30 -> "-0:30"."""
    sign = "-" if minutes < 0 else ""
    minutes = abs(minutes)
    return f"{sign}{minutes // MINUTES_PER_HOUR}:{minutes % MINUTES_PER_HOUR:02d}"
