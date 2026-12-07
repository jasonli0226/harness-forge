"""Choosing between versions."""

from __future__ import annotations

from collections.abc import Iterable

from versions.parse import parse_version, sort_key


def sort_versions(versions: Iterable[str]) -> list[str]:
    """Sort version strings from oldest to newest."""
    return sorted(versions, key=lambda v: sort_key(parse_version(v)))


def latest(versions: Iterable[str], include_prereleases: bool = True) -> str | None:
    """The newest version, or None if there is none to choose from."""
    pool = [v for v in versions
            if include_prereleases or not parse_version(v).is_prerelease]
    if not pool:
        return None
    return sort_versions(pool)[-1]


def newer_than(current: str, available: Iterable[str]) -> list[str]:
    """Versions in `available` that are newer than `current`, oldest first."""
    current_key = sort_key(parse_version(current))
    return [v for v in sort_versions(available)
            if sort_key(parse_version(v)) > current_key]
