"""Looking up past prices."""

from __future__ import annotations

from datetime import datetime

from pricing.book import PriceBook, PriceChange


def changes_for(book: PriceBook, sku: str) -> list[PriceChange]:
    """Every recorded change for `sku`, oldest first."""
    return [c for c in book.history if c.sku == sku]


def price_on(book: PriceBook, sku: str, when: datetime) -> int:
    """The price of `sku` in effect at `when`, from the recorded history."""
    current = None
    for change in changes_for(book, sku):
        if change.at <= when:
            current = change.new_cents
    if current is None:
        raise LookupError(f"no price for {sku!r} at {when.isoformat()}")
    return current
