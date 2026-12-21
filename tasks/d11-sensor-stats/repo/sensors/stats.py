"""Descriptive statistics."""

from __future__ import annotations

from collections.abc import Sequence

DECIMALS = 2


def summarize(values: Sequence[float]) -> dict[str, float | int | None]:
    """Count, mean, min and max of a sequence of numbers.

    The values are read more than once (one pass per statistic), so `values`
    must be a re-iterable sequence such as a list or tuple.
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
