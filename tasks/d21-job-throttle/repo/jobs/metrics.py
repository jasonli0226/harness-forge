"""Runner metrics."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field


@dataclass
class Metrics:
    """Counts of started and throttled jobs per tenant, plus a log of throttle notes."""

    started: Counter = field(default_factory=Counter)
    throttled: Counter = field(default_factory=Counter)
    notes: list[str] = field(default_factory=list)

    def reset(self) -> None:
        self.started.clear()
        self.throttled.clear()
        self.notes.clear()

    def summary(self) -> dict[str, tuple[int, int]]:
        """(started, throttled) per tenant, sorted by tenant."""
        tenants = sorted(set(self.started) | set(self.throttled))
        return {t: (self.started[t], self.throttled[t]) for t in tenants}
