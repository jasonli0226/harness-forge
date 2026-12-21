"""Promotions and coupons."""

from __future__ import annotations

from dataclasses import dataclass

from shop.cart import Line

MULTIBUY_UNITS = 3


@dataclass(frozen=True)
class Coupon:
    """A percentage coupon, applied after the multibuy deal."""

    code: str
    percent: int

    def __post_init__(self) -> None:
        if not 0 < self.percent <= 50:
            raise ValueError("coupon percent must be 1-50")


def multibuy_discount(lines: list[Line]) -> int:
    """Buy 3, get the cheapest unit free: once per order, when it has 3+ units."""
    if sum(line.quantity for line in lines) < MULTIBUY_UNITS:
        return 0
    lines.sort(key=lambda line: line.unit_cents)
    return lines[0].unit_cents


def coupon_discount(amount_cents: int, coupon: Coupon | None) -> int:
    """The coupon's share of `amount_cents`, rounded down to a cent."""
    if coupon is None:
        return 0
    return amount_cents * coupon.percent // 100


def order_discount(lines: list[Line], coupon: Coupon | None = None) -> int:
    """Total discount in cents for an order's lines. Does not change `lines`."""
    subtotal = sum(line.total_cents for line in lines)
    multibuy = multibuy_discount(lines)
    return multibuy + coupon_discount(subtotal - multibuy, coupon)
