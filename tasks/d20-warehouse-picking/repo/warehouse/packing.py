"""Packing slips."""

from __future__ import annotations

from collections.abc import Iterable

from warehouse.allocation import Allocation
from warehouse.orders import Order
from warehouse.skus import Sku


def packing_slip(order: Order, allocations: Iterable[Allocation], skus: dict[str, Sku]) -> str:
    """Text slip: header, then one row per allocation with batch and best-before."""
    rows = [f"Order {order.number} for {order.customer}" + (" [EXPRESS]" if order.express else "")]
    for a in allocations:
        if a.order != order.number:
            raise ValueError(f"allocation for {a.order} on slip for {order.number}")
        rows.append(f"{a.quantity} x {skus[a.sku].name} batch {a.batch} best before {a.expiry}")
    return "\n".join(rows)
