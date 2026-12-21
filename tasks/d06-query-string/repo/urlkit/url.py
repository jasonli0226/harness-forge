"""Splitting request targets into path, query and fragment."""

from __future__ import annotations

from dataclasses import dataclass, field

from urlkit.query import parse_query


@dataclass(frozen=True)
class Url:
    path: str
    query: dict[str, list[str]] = field(default_factory=dict)
    fragment: str = ""

    def first(self, key: str, default: str | None = None) -> str | None:
        values = self.query.get(key)
        return values[0] if values else default


def split_url(target: str) -> Url:
    """Split '/path?query#fragment' into its parts."""
    rest, _, fragment = target.partition("#")
    path, _, query = rest.partition("?")
    return Url(path or "/", parse_query(query), fragment)
