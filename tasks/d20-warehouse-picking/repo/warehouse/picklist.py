"""Pick routes through the warehouse."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from warehouse.allocation import Allocation


@dataclass(frozen=True)
class PickStop:
    location: str
    sku: str
    quantity: int


def _route_key(location: str) -> tuple[str, int]:
    aisle, _, slot = location.partition("-")
    return aisle, int(slot) if slot.isdigit() else 0


def pick_route(allocations: Iterable[Allocation]) -> list[PickStop]:
    """One stop per bin, walking aisles in order and slots upward within an aisle.

    Allocations from the same bin are combined into one stop.
    """
    totals: dict[tuple[str, str], int] = {}
    for a in allocations:
        totals[(a.location, a.sku)] = totals.get((a.location, a.sku), 0) + a.quantity
    stops = [PickStop(loc, sku, qty) for (loc, sku), qty in totals.items()]
    return sorted(stops, key=lambda s: _route_key(s.location))
