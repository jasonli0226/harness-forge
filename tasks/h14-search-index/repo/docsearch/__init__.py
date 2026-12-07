"""Full-text search over help-centre articles."""

from docsearch.index import InvertedIndex
from docsearch.search import search
from docsearch.tokens import tokenize

__all__ = ["InvertedIndex", "search", "tokenize"]
