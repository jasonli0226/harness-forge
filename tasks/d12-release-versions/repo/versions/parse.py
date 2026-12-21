"""Parsing 'MAJOR.MINOR.PATCH[-PRERELEASE]' version strings."""

from __future__ import annotations

from typing import NamedTuple

PARTS = 3
PRE_SEP = "-"


class Version(NamedTuple):
    major: int
    minor: int
    patch: int
    pre: str = ""  # e.g. "rc.1"; empty for a final release

    @property
    def is_prerelease(self) -> bool:
        return bool(self.pre)

    def __str__(self) -> str:
        core = f"{self.major}.{self.minor}.{self.patch}"
        return f"{core}{PRE_SEP}{self.pre}" if self.pre else core


def parse_version(text: str) -> Version:
    """Parse a version string; a leading 'v' is allowed."""
    cleaned = text.strip()
    if cleaned[:1] in ("v", "V"):
        cleaned = cleaned[1:]
    core, _, pre = cleaned.partition(PRE_SEP)
    numbers = core.split(".")
    if len(numbers) != PARTS or not all(n.isdigit() for n in numbers):
        raise ValueError(f"not a version: {text!r}")
    major, minor, patch = (int(n) for n in numbers)
    return Version(major, minor, patch, pre)


def sort_key(version: Version) -> tuple:
    """Key that orders versions from oldest to newest."""
    return (version.major, version.minor, version.patch, version.pre)
