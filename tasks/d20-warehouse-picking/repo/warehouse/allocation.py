"""Allocating stock to orders."""

from __future__ import annotations

from dataclasses import dataclass

from warehouse.bins import StockRoom
from warehouse.orders import Order


class AllocationError(RuntimeError):
    """There is not enough stock to fill an order."""


@dataclass(frozen=True)
class Allocation:
    """Units of one order line taken from one bin."""

    order: str
    sku: str
    location: str
    batch: str
    expiry: str
    quantity: int


def allocate(order: Order, stock: StockRoom) -> list[Allocation]:
    """Take stock for every line of `order`, first-expiring batch first.

    Bins with the same best-before date are used in location order. Bin
    quantities are reduced. If any line cannot be filled, nothing is taken
    and AllocationError is raised.
    """
    plan: list[Allocation] = []
    for line in order.lines:
        needed = line.quantity
        bins = sorted(stock.for_sku(line.sku), key=lambda b: (b.expiry_sort, b.location))
        for b in bins:
            if needed == 0:
                break
            already = sum(a.quantity for a in plan if a.location == b.location)
            take = min(needed, b.quantity - already)
            if take > 0:
                plan.append(Allocation(order.number, line.sku, b.location, b.batch, b.expiry, take))
                needed -= take
        if needed:
            raise AllocationError(f"{order.number}: short {needed} x {line.sku}")
    for a in plan:
        stock.get(a.location).quantity -= a.quantity
    return plan
