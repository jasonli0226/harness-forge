"""Clock-time helpers. Times are minutes since midnight."""

from __future__ import annotations

MINUTES_PER_HOUR = 60
MINUTES_PER_DAY = 24 * MINUTES_PER_HOUR


def parse_time(text: str) -> int:
    """Parse 'HH:MM' into minutes since midnight."""
    hours, sep, minutes = text.strip().partition(":")
    if not sep or not hours.isdigit() or not minutes.isdigit() or len(minutes) != 2:
        raise ValueError(f"invalid time: {text!r}")
    value = int(hours) * MINUTES_PER_HOUR + int(minutes)
    if int(minutes) >= MINUTES_PER_HOUR or value > MINUTES_PER_DAY:
        raise ValueError(f"invalid time: {text!r}")
    return value


def format_time(minutes: int) -> str:
    """Format minutes since midnight as 'HH:MM'."""
    return f"{minutes // MINUTES_PER_HOUR:02d}:{minutes % MINUTES_PER_HOUR:02d}"
