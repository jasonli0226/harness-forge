"""Checking out a cart."""

from dataclasses import dataclass

from loyalty.cart import apply_discount, line_total
from loyalty.points import points_for, with_tier_bonus


@dataclass(frozen=True)
class Receipt:
    total_cents: int
    points: int


def checkout(items, tier="basic", code=None):
    """Total the cart and work out the loyalty points it earns."""
    subtotal = sum(line_total(item) for item in items)
    total = apply_discount(subtotal, code)
    points = sum(points_for(line_total(item)) for item in items)
    return Receipt(total, with_tier_bonus(points, tier))
