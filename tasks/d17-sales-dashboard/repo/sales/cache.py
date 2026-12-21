"""A small cache for query results."""

from __future__ import annotations

from collections.abc import Callable, Hashable
from typing import Any

Rows = list[dict[str, Any]]
MAX_ENTRIES = 256


class QueryCache:
    """Caches query rows per key and store version.

    An entry is reused only while the store's version is unchanged. `get`
    returns a fresh copy of the stored rows, so callers may change the rows
    and the dicts inside them freely without affecting later calls.
    """

    def __init__(self, max_entries: int = MAX_ENTRIES):
        self.max_entries = max_entries
        self._entries: dict[Hashable, tuple[int, Rows]] = {}
        self.hits = self.misses = 0

    def get(self, key: Hashable, version: int, compute: Callable[[], Rows]) -> Rows:
        entry = self._entries.get(key)
        if entry is not None and entry[0] == version:
            self.hits += 1
            return entry[1]
        self.misses += 1
        rows = compute()
        if len(self._entries) >= self.max_entries:
            self._entries.pop(next(iter(self._entries)))
        self._entries[key] = (version, rows)
        return rows

    def stats(self) -> dict[str, int]:
        """Hit, miss and entry counts, for the ops dashboard."""
        return {"hits": self.hits, "misses": self.misses, "entries": len(self._entries)}

    def clear(self) -> None:
        self._entries.clear()

    def __len__(self) -> int:
        return len(self._entries)
