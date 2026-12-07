"""Catalog pricing.

Unit prices depend on the product's base price and on its quantity tiers
(e.g. 10% off from 10 units). Computed unit prices are memoized per
(sku, quantity) because quotes for large carts look the same products up
many times.
"""

from __future__ import annotations

from dataclasses import dataclass, field

PERCENT = 100


class UnknownProduct(KeyError):
    """Raised for a SKU that is not in the catalog."""


@dataclass
class Product:
    sku: str
    base_price: int
    tiers: list[tuple[int, int]] = field(default_factory=list)  # (min_qty, pct_off)

    def discount_for(self, qty: int) -> int:
        pct = 0
        for min_qty, pct_off in self.tiers:
            if qty >= min_qty:
                pct = max(pct, pct_off)
        return pct


class Catalog:
    def __init__(self) -> None:
        self._products: dict[str, Product] = {}
        self._cache: dict[tuple[str, int], int] = {}

    def add_product(self, sku: str, base_price: int) -> None:
        if base_price < 0:
            raise ValueError("price cannot be negative")
        self._products[sku] = Product(sku, base_price)
        self._invalidate(sku)

    def set_base_price(self, sku: str, base_price: int) -> None:
        if base_price < 0:
            raise ValueError("price cannot be negative")
        self._product(sku).base_price = base_price
        self._invalidate(sku)

    def add_tier(self, sku: str, min_qty: int, pct_off: int) -> None:
        if not 0 <= pct_off <= PERCENT:
            raise ValueError("pct_off must be between 0 and 100")
        product = self._product(sku)
        product.tiers.append((min_qty, pct_off))
        product.tiers.sort()
        self._invalidate(sku)

    def remove_product(self, sku: str) -> None:
        self._product(sku)
        del self._products[sku]
        self._invalidate(sku)

    def unit_price(self, sku: str, qty: int = 1) -> int:
        key = (sku, qty)
        if key not in self._cache:
            product = self._product(sku)
            pct = product.discount_for(qty)
            self._cache[key] = product.base_price * (PERCENT - pct) // PERCENT
        return self._cache[key]

    def quote(self, lines: list[tuple[str, int]]) -> int:
        """Total price in cents for (sku, qty) lines."""
        return sum(self.unit_price(sku, qty) * qty for sku, qty in lines)

    def _product(self, sku: str) -> Product:
        try:
            return self._products[sku]
        except KeyError:
            raise UnknownProduct(sku) from None

    def _invalidate(self, sku: str) -> None:
        self._cache.pop(sku, None)
