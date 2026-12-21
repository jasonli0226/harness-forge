"""Money rounding."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal


def round_to_cents(value: Decimal) -> int:
    """Round an amount in cents to a whole cent, halves away from zero."""
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def apply_percent_off(cents: int, percent: int) -> int:
    """`cents` reduced by `percent` percent, rounded to a whole cent."""
    if not 0 <= percent <= 90:
        raise ValueError("percent must be 0-90")
    return round_to_cents(Decimal(cents) * (100 - percent) / 100)
