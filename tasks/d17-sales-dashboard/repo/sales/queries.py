"""Queries over the event store."""

from __future__ import annotations

from collections import defaultdict
from datetime import date

from sales.cache import QueryCache, Rows
from sales.store import EventStore


def _by(store: EventStore, day: date, region: str | None, field: str) -> Rows:
    units: dict[str, int] = defaultdict(int)
    revenue: dict[str, int] = defaultdict(int)
    for sale in store.on_day(day, region):
        key = getattr(sale, field)
        units[key] += sale.units
        revenue[key] += sale.amount_cents
    rows = [{field: key, "units": units[key], "revenue_cents": revenue[key]} for key in units]
    rows.sort(key=lambda row: (-row["revenue_cents"], row[field]))
    return rows


def sales_by_product(store: EventStore, cache: QueryCache, day: date,
                     region: str | None = None) -> Rows:
    """One row per SKU sold on `day`: {"sku", "units", "revenue_cents"}.

    Rows are sorted by revenue, highest first, then by SKU.
    """
    return cache.get(("product", day, region), store.version,
                     lambda: _by(store, day, region, "sku"))


def sales_by_region(store: EventStore, cache: QueryCache, day: date) -> Rows:
    """One row per region with sales on `day`: {"region", "units", "revenue_cents"}."""
    return cache.get(("region", day), store.version,
                     lambda: _by(store, day, None, "region"))
