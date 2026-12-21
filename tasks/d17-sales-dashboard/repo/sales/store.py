"""In-memory event store."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date

from sales.events import Sale


class EventStore:
    """Sales in arrival order. `version` goes up by one on every change."""

    def __init__(self, sales: Iterable[Sale] = ()):
        self._sales: list[Sale] = []
        self.version = 0
        self.extend(sales)

    def add(self, sale: Sale) -> None:
        self._sales.append(sale)
        self.version += 1

    def extend(self, sales: Iterable[Sale]) -> None:
        for sale in sales:
            self.add(sale)

    def on_day(self, day: date, region: str | None = None) -> list[Sale]:
        """Sales on `day`, optionally only those in `region`."""
        return [s for s in self._sales
                if s.day == day and (region is None or s.region == region)]

    def days(self) -> list[date]:
        return sorted({s.day for s in self._sales})

    def __len__(self) -> int:
        return len(self._sales)
