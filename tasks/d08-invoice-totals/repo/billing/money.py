"""Money helpers. Internally every amount is an integer number of cents."""

from __future__ import annotations

CENTS_PER_UNIT = 100
PERCENT = 100


def to_cents(amount: float | int) -> int:
    """Convert an amount in currency units (e.g. 19.99) to integer cents."""
    if amount < 0:
        raise ValueError("amounts must not be negative")
    return int(amount * CENTS_PER_UNIT)


def percent_of(cents: int, rate_pct: float) -> int:
    """`rate_pct` percent of `cents`, rounded half up to a whole cent."""
    return int(cents * rate_pct / PERCENT + 0.5)


def format_cents(cents: int) -> str:
    """Format cents as a dollar string, e.g. 123456 -> '$1,234.56'."""
    sign = "-" if cents < 0 else ""
    units, rest = divmod(abs(cents), CENTS_PER_UNIT)
    return f"{sign}${units:,}.{rest:02d}"
