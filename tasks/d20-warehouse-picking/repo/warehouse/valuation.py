"""Stock value and write-offs."""

from __future__ import annotations

from datetime import date

from warehouse.bins import NO_EXPIRY, StockRoom, date_key
from warehouse.skus import Sku


def write_offs(stock: StockRoom, day: date) -> list[str]:
    """Locations whose stock is past its best-before month on `day` (strictly before it)."""
    month = date_key(day)
    return [b.location for b in stock
            if b.quantity > 0 and b.expiry != NO_EXPIRY and b.expiry_sort < month]


def stock_value_cents(stock: StockRoom, skus: dict[str, Sku], day: date) -> int:
    """Cost value of the stock on hand on `day`, leaving out stock to be written off."""
    gone = set(write_offs(stock, day))
    return sum(b.quantity * skus[b.sku].unit_cost_cents for b in stock if b.location not in gone)
