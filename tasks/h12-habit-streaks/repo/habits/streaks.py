"""Streaks of consecutive days."""

from datetime import timedelta

ONE_DAY = timedelta(days=1)


def current_streak(days, today):
    """Number of consecutive days with a check-in, ending today or yesterday."""
    days = set(days)
    cursor = today if today in days else today - ONE_DAY
    streak = 0
    while cursor in days:
        streak += 1
        cursor -= ONE_DAY
    return streak


def longest_streak(days):
    """Length of the longest run of consecutive days."""
    best = run = 0
    previous = None
    for day in sorted(set(days)):
        run = run + 1 if previous is not None and day - previous == ONE_DAY else 1
        best = max(best, run)
        previous = day
    return best
