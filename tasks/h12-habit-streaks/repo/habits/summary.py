"""Weekly summaries."""

from collections import Counter

from habits.timeutil import local_day

WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def checkins_per_weekday(timestamps, tz):
    """Count check-ins per weekday name in timezone `tz`, all seven keys present."""
    counts = Counter(WEEKDAYS[local_day(ts, tz).weekday()] for ts in timestamps)
    return {name: counts.get(name, 0) for name in WEEKDAYS}
