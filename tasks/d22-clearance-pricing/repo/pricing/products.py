"""Products."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Product:
    sku: str
    name: str
    category: str


def parse_products(text: str) -> tuple[list[Product], dict[str, int]]:
    """Products and their starting prices from lines of "sku,name,category,price".

    Prices are like "20.00" and are returned in cents, keyed by SKU.
    """
    products, prices = [], {}
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) != 4:
            raise ValueError(f"product line {number}: expected 4 fields")
        sku, name, category, price = parts
        whole, _, cents = price.partition(".")
        if not whole.isdigit() or len(cents) != 2 or not cents.isdigit():
            raise ValueError(f"product line {number}: bad price {price!r}")
        if sku in prices:
            raise ValueError(f"product line {number}: duplicate sku {sku!r}")
        products.append(Product(sku, name, category))
        prices[sku] = int(whole) * 100 + int(cents)
    return products, prices
