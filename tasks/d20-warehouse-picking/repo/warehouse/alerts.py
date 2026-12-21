"""Stock that is about to expire."""

from __future__ import annotations

from datetime import date

from warehouse.bins import NO_EXPIRY, StockRoom, date_key


def expiring_by(stock: StockRoom, day: date) -> list[str]:
    """Locations of bins with stock whose best-before month is on or before `day`'s month.

    The result is sorted by best-before date, earliest first, then location.
    """
    cutoff = date_key(day)
    hits = [b for b in stock if b.quantity > 0 and b.expiry != NO_EXPIRY and b.expiry_sort <= cutoff]
    return [b.location for b in sorted(hits, key=lambda b: (b.expiry_sort, b.location))]
