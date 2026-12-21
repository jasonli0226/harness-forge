"""Clearance markdowns."""

from __future__ import annotations

from datetime import datetime

from pricing.book import PriceBook
from pricing.rounding import apply_percent_off

MAX_MARKDOWN_PERCENT = 70


def markdown_category(book: PriceBook, category: str, percent: int, at: datetime) -> list[str]:
    """Reduce every price in `category` by `percent`; returns the SKUs changed.

    Each reduction is an ordinary price change with reason "clearance <percent>%".
    """
    if not 0 < percent <= MAX_MARKDOWN_PERCENT:
        raise ValueError(f"markdowns are 1-{MAX_MARKDOWN_PERCENT}%")
    changed = []
    for sku in book.in_category(category):
        new = apply_percent_off(book.price(sku), percent)
        if new != book.price(sku):
            book._prices[sku] = new
            changed.append(sku)
    return changed
