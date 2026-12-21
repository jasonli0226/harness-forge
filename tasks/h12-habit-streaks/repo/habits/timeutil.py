"""Timestamp helpers. Timestamps arrive as ISO 8601 text with a UTC offset."""

from datetime import datetime


def parse_timestamp(text):
    """Parse an ISO 8601 timestamp that carries a UTC offset."""
    moment = datetime.fromisoformat(text)
    if moment.tzinfo is None:
        raise ValueError(f"timestamp {text!r} has no UTC offset")
    return moment


def local_day(text, tz):
    """Return the calendar date, in timezone `tz`, of the instant `text`."""
    moment = parse_timestamp(text)
    return moment.replace(tzinfo=tz).date()
