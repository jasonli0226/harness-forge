"""Customer quotes."""

from __future__ import annotations

from pricing.book import PriceBook

BULK_THRESHOLD = 10
BULK_PERCENT_OFF = 5


class QuoteService:
    """Quotes for a basket of SKUs and quantities.

    Unit prices are cached and refreshed whenever the price book's version
    changes. Ten or more units of one SKU get 5% off that line.
    """

    def __init__(self, book: PriceBook):
        self.book = book
        self._units: dict[str, int] = {}
        self._version = -1

    def _unit(self, sku: str) -> int:
        if self._version != self.book.version:
            self._units.clear()
            self._version = self.book.version
        if sku not in self._units:
            self._units[sku] = self.book.price(sku)
        return self._units[sku]

    def line_total(self, sku: str, quantity: int) -> int:
        if quantity < 1:
            raise ValueError("quantity must be at least 1")
        total = self._unit(sku) * quantity
        if quantity >= BULK_THRESHOLD:
            total -= total * BULK_PERCENT_OFF // 100
        return total

    def quote(self, basket: dict[str, int]) -> int:
        """Total in cents for `basket` ({sku: quantity})."""
        return sum(self.line_total(sku, qty) for sku, qty in sorted(basket.items()))
