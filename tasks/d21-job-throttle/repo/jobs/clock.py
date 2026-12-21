"""Clocks. Production uses the monotonic clock; tests use FakeClock."""

from __future__ import annotations

MS_PER_S = 1000


class FakeClock:
    """A manually advanced monotonic clock with millisecond resolution."""

    def __init__(self, start_ms: int = 0):
        self._ms = start_ms

    def now_ms(self) -> int:
        """Milliseconds since an arbitrary start."""
        return self._ms

    def now(self) -> float:
        """Seconds since the same start, as a float."""
        return self._ms / MS_PER_S

    def advance_ms(self, ms: int) -> None:
        if ms < 0:
            raise ValueError("clocks do not run backwards")
        self._ms += ms
