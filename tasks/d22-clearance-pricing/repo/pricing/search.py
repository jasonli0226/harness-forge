"""Catalogue search, sorted by price."""

from __future__ import annotations

from pricing.book import PriceBook


class SearchIndex:
    """Finds products by word and returns them cheapest first.

    The price-sorted order is cached and rebuilt when the book's version changes.
    """

    def __init__(self, book: PriceBook):
        self.book = book
        self._order: list[str] = []
        self._version = -1

    def _by_price(self) -> list[str]:
        if self._version != self.book.version:
            prices = self.book.snapshot()
            self._order = sorted(prices, key=lambda sku: (prices[sku], sku))
            self._version = self.book.version
        return self._order

    def find(self, word: str) -> list[tuple[str, int]]:
        """(sku, price) for products whose name or category contains `word`, cheapest first."""
        word = word.lower()
        matches = {sku for sku, p in self.book.products.items()
                   if word in p.name.lower() or word in p.category.lower()}
        return [(sku, self.book.price(sku)) for sku in self._by_price() if sku in matches]
