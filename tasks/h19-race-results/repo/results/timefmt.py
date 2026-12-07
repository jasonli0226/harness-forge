"""Formatting elapsed times."""

SECONDS_PER_MINUTE = 60
MINUTES_PER_HOUR = 60


def format_time(seconds):
    """Format a non-negative elapsed time given in (fractional) seconds.

    The time is rounded to the nearest whole second, halves rounding up,
    and shown as "M:SS", or as "H:MM:SS" when it is an hour or more.
    """
    if seconds < 0:
        raise ValueError("elapsed time cannot be negative")
    minutes, secs = divmod(seconds, SECONDS_PER_MINUTE)
    hours, minutes = divmod(int(minutes), MINUTES_PER_HOUR)
    secs = int(secs + 0.5)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def format_gap(seconds):
    """Format a gap behind the leader as "+M:SS" (or "+H:MM:SS")."""
    return "+" + format_time(seconds)
