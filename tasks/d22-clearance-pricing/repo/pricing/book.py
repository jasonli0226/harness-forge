"""The price book: current prices and how they changed."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime

from pricing.products import Product


@dataclass(frozen=True)
class PriceChange:
    sku: str
    old_cents: int
    new_cents: int
    at: datetime
    reason: str


class PriceBook:
    """Current prices by SKU.

    Every price change goes through `set_price`, which records a PriceChange
    and increases `version` by one. Caches built from the book compare
    `version` to know when their contents are out of date.
    """

    def __init__(self, products: Iterable[Product], prices: dict[str, int], at: datetime):
        self.products = {p.sku: p for p in products}
        missing = set(self.products) ^ set(prices)
        if missing:
            raise ValueError(f"products and prices do not match: {sorted(missing)}")
        self._prices = dict(prices)
        self.history: list[PriceChange] = [
            PriceChange(sku, cents, cents, at, "initial") for sku, cents in sorted(prices.items())
        ]
        self.version = 0

    def price(self, sku: str) -> int:
        try:
            return self._prices[sku]
        except KeyError:
            raise KeyError(f"unknown sku {sku!r}") from None

    def set_price(self, sku: str, cents: int, at: datetime, reason: str) -> None:
        if sku not in self._prices:
            raise KeyError(f"unknown sku {sku!r}")
        if cents <= 0:
            raise ValueError("prices must be positive")
        old = self._prices[sku]
        self._prices[sku] = cents
        self.history.append(PriceChange(sku, old, cents, at, reason))
        self.version += 1

    def in_category(self, category: str) -> list[str]:
        return sorted(sku for sku, p in self.products.items() if p.category == category)

    def categories(self) -> list[str]:
        return sorted({p.category for p in self.products.values()})

    def snapshot(self) -> dict[str, int]:
        return dict(self._prices)
