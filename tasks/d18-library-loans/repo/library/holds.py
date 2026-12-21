"""Holds: members queueing for an item that is out."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import date

from library.opening import OpeningCalendar

PICKUP_OPEN_DAYS = 3


@dataclass
class HoldShelf:
    """Waiting lists per barcode, and items set aside for pickup.

    When a held item comes back, it is set aside for the first member in the
    queue, who can collect it until the third open day after the return.
    """

    calendar: OpeningCalendar
    queues: dict[str, deque[str]] = field(default_factory=dict)
    set_aside: dict[str, tuple[str, date]] = field(default_factory=dict)

    def place(self, barcode: str, card: str) -> int:
        """Queue `card` for `barcode`; returns the member's place in the queue (1-based)."""
        queue = self.queues.setdefault(barcode, deque())
        if card in queue:
            raise ValueError(f"{card} already holds {barcode}")
        queue.append(card)
        return len(queue)

    def item_returned(self, barcode: str, day: date) -> tuple[str, date] | None:
        """Set the item aside for the next member; returns (card, pickup deadline)."""
        queue = self.queues.get(barcode)
        if not queue:
            return None
        card = queue.popleft()
        deadline = self.calendar.nth_open_day_after(day, PICKUP_OPEN_DAYS)
        self.set_aside[barcode] = (card, deadline)
        return card, deadline

    def expired(self, today: date) -> list[str]:
        """Barcodes whose pickup deadline has passed on `today`."""
        return sorted(b for b, (_, deadline) in self.set_aside.items() if deadline < today)
