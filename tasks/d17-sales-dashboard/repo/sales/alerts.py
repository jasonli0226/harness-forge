"""Alerts for products that are not selling."""

from __future__ import annotations

from datetime import date

from sales.cache import QueryCache
from sales.queries import sales_by_product
from sales.store import EventStore

DEFAULT_COUNT = 3


def slow_movers(store: EventStore, cache: QueryCache, day: date,
                count: int = DEFAULT_COUNT) -> list[str]:
    """The `count` SKUs with the fewest units sold on `day`, fewest first."""
    rows = sales_by_product(store, cache, day)
    rows.sort(key=lambda row: (row["units"], row["sku"]))
    return [row["sku"] for row in rows[:count]]
