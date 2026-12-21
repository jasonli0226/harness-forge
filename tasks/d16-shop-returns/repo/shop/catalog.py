"""Products for sale."""

from __future__ import annotations

from dataclasses import dataclass

CATEGORIES = ("food", "kitchen", "books")


@dataclass(frozen=True)
class Product:
    """A product. `price_cents` is the tax-inclusive unit price."""

    sku: str
    name: str
    price_cents: int
    category: str


class Catalog:
    """Products by SKU."""

    def __init__(self, products: list[Product]):
        self._by_sku: dict[str, Product] = {}
        for product in products:
            if product.sku in self._by_sku:
                raise ValueError(f"duplicate sku {product.sku!r}")
            self._by_sku[product.sku] = product

    def get(self, sku: str) -> Product:
        try:
            return self._by_sku[sku]
        except KeyError:
            raise KeyError(f"unknown sku {sku!r}") from None

    def __contains__(self, sku: str) -> bool:
        return sku in self._by_sku

    def __len__(self) -> int:
        return len(self._by_sku)


def parse_catalog(text: str) -> Catalog:
    """Products from lines of "sku,name,price,category"; price like "12.50"."""
    products = []
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) != 4:
            raise ValueError(f"catalog line {number}: expected 4 fields")
        sku, name, price, category = parts
        if category not in CATEGORIES:
            raise ValueError(f"catalog line {number}: unknown category {category!r}")
        units, _, cents = price.partition(".")
        if not units.isdigit() or not (cents.isdigit() and len(cents) == 2):
            raise ValueError(f"catalog line {number}: bad price {price!r}")
        products.append(Product(sku, name, int(units) * 100 + int(cents), category))
    return Catalog(products)
