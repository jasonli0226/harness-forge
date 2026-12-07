"""A user's check-ins for one habit."""

from habits.streaks import current_streak, longest_streak
from habits.timeutil import local_day


class HabitLog:
    """Check-ins for one habit, kept as calendar days in the user's timezone."""

    def __init__(self, tz):
        self.tz = tz
        self.days = set()

    def check_in(self, timestamp):
        """Record a check-in at `timestamp` (ISO 8601 text with an offset)."""
        self.days.add(local_day(timestamp, self.tz))

    def current_streak(self, today):
        return current_streak(self.days, today)

    def longest_streak(self):
        return longest_streak(self.days)
