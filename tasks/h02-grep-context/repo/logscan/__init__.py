"""Search log text and print matches with surrounding context, like grep."""

from logscan.context import context_groups
from logscan.search import SEPARATOR, find_hits, search

__all__ = ["SEPARATOR", "context_groups", "find_hits", "search"]
