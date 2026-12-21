"""When the library is open."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date, timedelta

SUNDAY = 6
ONE_DAY = timedelta(days=1)


class OpeningCalendar:
    """Open every day except Sundays and the listed closure dates."""

    def __init__(self, closures: Iterable[date] = ()):
        self.closures = frozenset(closures)

    def is_open(self, day: date) -> bool:
        return day.weekday() != SUNDAY and day not in self.closures

    def next_open_day(self, day: date) -> date:
        """The first open day strictly after `day`."""
        day += ONE_DAY
        while not self.is_open(day):
            day += ONE_DAY
        return day

    def previous_open_day(self, day: date) -> date:
        """The last open day strictly before `day`."""
        day -= ONE_DAY
        while not self.is_open(day):
            day -= ONE_DAY
        return day

    def nth_open_day_after(self, start: date, n: int) -> date:
        """The n-th open day after `start` (n >= 1); `start` itself is not counted."""
        if n < 1:
            raise ValueError("n must be at least 1")
        day = start
        for _ in range(n):
            day = self.next_open_day(day)
        return day

    def loan_end(self, start: date, n: int) -> date:
        """The first open day after an n-open-day period that begins after `start`.

        This is the first day on which something lent for that period is late.
        """
        return self.next_open_day(self.nth_open_day_after(start, n))

    def open_days_between(self, first: date, last: date) -> int:
        """Open days d with first < d <= last (0 when last <= first)."""
        count, day = 0, first
        while day < last:
            day += ONE_DAY
            if self.is_open(day):
                count += 1
        return count
