"""Descriptive statistics."""

from __future__ import annotations

from collections.abc import Iterable

DECIMALS = 2


def summarize(values: Iterable[float]) -> dict[str, float | int | None]:
    """Count, mean, min and max of `values` (any iterable of numbers).

    Mean, min and max are None when there are no values.
    """
    count = sum(1 for _ in values)
    if count == 0:
        return {"count": 0, "mean": None, "min": None, "max": None}
    total = sum(values)
    return {
        "count": count,
        "mean": round(total / count, DECIMALS),
        "min": min(values, default=None),
        "max": max(values, default=None),
    }
