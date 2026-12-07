"""Clocks. The scheduler only needs an object with a `now()` method (seconds)."""

from __future__ import annotations

import time


class MonotonicClock:
    """Real time, for production use."""

    def now(self) -> float:
        return time.monotonic()


class ManualClock:
    """A clock that only moves when told to, for tests and simulations."""

    def __init__(self, start: float = 0.0) -> None:
        self._now = start

    def now(self) -> float:
        return self._now

    def advance(self, seconds: float) -> None:
        if seconds < 0:
            raise ValueError("time cannot go backwards")
        self._now += seconds

    def set(self, when: float) -> None:
        if when < self._now:
            raise ValueError("time cannot go backwards")
        self._now = when
