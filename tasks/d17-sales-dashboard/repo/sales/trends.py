"""Day-over-day comparisons."""

from __future__ import annotations

from datetime import date, timedelta

from sales.cache import QueryCache
from sales.queries import sales_by_product
from sales.store import EventStore


def change_percent(before: int, after: int) -> float | None:
    """Percentage change from `before` to `after`, one decimal; None if `before` is 0."""
    if before == 0:
        return None
    return round((after - before) * 100 / before, 1)


def day_over_day(store: EventStore, cache: QueryCache, day: date) -> dict[str, float | None]:
    """Revenue change per SKU from the previous day to `day`, for SKUs sold on `day`."""
    today = {r["sku"]: r["revenue_cents"] for r in sales_by_product(store, cache, day)}
    yesterday = {r["sku"]: r["revenue_cents"]
                 for r in sales_by_product(store, cache, day - timedelta(days=1))}
    return {sku: change_percent(yesterday.get(sku, 0), cents) for sku, cents in today.items()}
