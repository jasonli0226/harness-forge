"""A tiny memoization decorator for pure functions with hashable arguments."""

from __future__ import annotations

import functools
from collections.abc import Callable
from typing import Any


def memoize(func: Callable[..., Any]) -> Callable[..., Any]:
    """Cache `func`'s results by the arguments it was called with."""
    cache: dict[Any, Any] = {}
    stats = {"hits": 0, "misses": 0}

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        key = args
        if key in cache:
            stats["hits"] += 1
            return cache[key]
        stats["misses"] += 1
        result = func(*args, **kwargs)
        cache[key] = result
        return result

    def cache_clear() -> None:
        cache.clear()
        stats.update(hits=0, misses=0)

    wrapper.cache_clear = cache_clear  # type: ignore[attr-defined]
    wrapper.cache_stats = lambda: dict(stats)  # type: ignore[attr-defined]
    return wrapper
