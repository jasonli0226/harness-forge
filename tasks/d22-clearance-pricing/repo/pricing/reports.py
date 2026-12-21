"""Price-change reports for the trading team."""

from __future__ import annotations

from collections import Counter
from datetime import datetime

from pricing.book import PriceBook


def changes_between(book: PriceBook, start: datetime, end: datetime) -> list[str]:
    """One line per real price change with start <= time < end, oldest first.

    Lines read "sku old -> new (reason)" with prices in cents. Initial prices
    are not changes.
    """
    lines = []
    for change in book.history:
        if change.reason == "initial" or not start <= change.at < end:
            continue
        lines.append(f"{change.sku} {change.old_cents} -> {change.new_cents} ({change.reason})")
    return lines


def changes_by_reason(book: PriceBook) -> dict[str, int]:
    """How many price changes were made for each reason (initial prices excluded)."""
    counts = Counter(c.reason for c in book.history if c.reason != "initial")
    return dict(sorted(counts.items()))
