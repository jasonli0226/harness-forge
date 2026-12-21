"""CSV export for the finance team."""

from __future__ import annotations

from datetime import date

from sales.cache import QueryCache
from sales.queries import sales_by_region
from sales.store import EventStore


def to_csv(store: EventStore, cache: QueryCache, day: date) -> str:
    """Per-region sales on `day` as CSV with a header; revenue like "12.50"."""
    rows = sales_by_region(store, cache, day)
    for row in rows:
        cents = row.pop("revenue_cents")
        row["revenue"] = f"{cents // 100}.{cents % 100:02d}"
    lines = ["region,units,revenue"]
    lines += [f"{r['region']},{r['units']},{r['revenue']}" for r in rows]
    return "\n".join(lines) + "\n"
