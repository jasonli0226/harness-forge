"""The daily sales report."""

from __future__ import annotations

from datetime import date

from sales.cache import QueryCache
from sales.queries import sales_by_product
from sales.store import EventStore


def _money(cents: int) -> str:
    return f"{cents // 100}.{cents % 100:02d}"


def daily_report(store: EventStore, cache: QueryCache, day: date) -> str:
    """Text report: one row per SKU, then a TOTAL row."""
    rows = sales_by_product(store, cache, day)
    rows.append({
        "sku": "TOTAL",
        "units": sum(r["units"] for r in rows),
        "revenue_cents": sum(r["revenue_cents"] for r in rows),
    })
    lines = [f"Sales {day.isoformat()}"]
    lines += [f"{r['sku']:<10}{r['units']:>6}{_money(r['revenue_cents']):>12}" for r in rows]
    return "\n".join(lines)
