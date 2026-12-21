"""Shipping prices: a fee per box plus a charge per started kilogram."""

from __future__ import annotations

from shop.order import Item, Order
from shop.packing import pack

BOX_LIMIT_G = 5000
BOX_FEE_CENTS = 499
PER_KG_CENTS = 120
GRAMS_PER_KG = 1000


def box_cost(box: list[Item]) -> int:
    weight = sum(item.weight_g for item in box)
    started_kg = -(-weight // GRAMS_PER_KG)
    return BOX_FEE_CENTS + started_kg * PER_KG_CENTS


def quote(order: Order) -> int:
    """Shipping cost in cents for the whole order."""
    boxes = pack(order.lines, BOX_LIMIT_G)
    return sum(box_cost(box) for box in boxes)


def estimate_boxes(items: list[Item]) -> int:
    """How many boxes these items would need."""
    return len(pack(items, BOX_LIMIT_G))
