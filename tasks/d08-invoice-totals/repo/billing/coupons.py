"""Coupon codes. A coupon is either a fixed amount or a percentage off."""

from __future__ import annotations

from billing.invoice import Invoice
from billing.money import percent_of, to_cents

COUPONS: dict[str, tuple[str, float]] = {
    "SAVE5": ("fixed", 5.00),
    "WELCOME": ("fixed", 4.10),
    "SNACK": ("fixed", 0.29),
    "TENOFF": ("percent", 10),
}


class UnknownCoupon(KeyError):
    pass


def apply_coupon(invoice: Invoice, code: str) -> int:
    """Apply a coupon to the invoice and return the discount in cents."""
    try:
        kind, value = COUPONS[code.upper()]
    except KeyError:
        raise UnknownCoupon(code) from None
    if kind == "fixed":
        discount = to_cents(value)
    else:
        discount = percent_of(invoice.subtotal_cents(), value)
    invoice.discount_cents += discount
    return discount
