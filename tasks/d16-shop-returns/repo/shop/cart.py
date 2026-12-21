"""Shopping carts."""

from __future__ import annotations

from dataclasses import dataclass

from shop.catalog import Catalog, Product

MAX_QUANTITY = 20


@dataclass
class Line:
    """A product and a quantity in a cart."""

    product: Product
    quantity: int

    @property
    def unit_cents(self) -> int:
        return self.product.price_cents

    @property
    def total_cents(self) -> int:
        return self.product.price_cents * self.quantity


class Cart:
    """A customer's cart.

    `lines` keeps the order in which products were first added. Adding a
    product that is already in the cart increases that line's quantity.
    """

    def __init__(self, catalog: Catalog):
        self.catalog = catalog
        self.lines: list[Line] = []

    def add(self, sku: str, quantity: int = 1) -> Line:
        if not 1 <= quantity <= MAX_QUANTITY:
            raise ValueError(f"quantity must be 1-{MAX_QUANTITY}")
        product = self.catalog.get(sku)
        for line in self.lines:
            if line.product.sku == sku:
                if line.quantity + quantity > MAX_QUANTITY:
                    raise ValueError(f"at most {MAX_QUANTITY} of {sku!r}")
                line.quantity += quantity
                return line
        line = Line(product, quantity)
        self.lines.append(line)
        return line

    def remove(self, sku: str) -> None:
        before = len(self.lines)
        self.lines = [line for line in self.lines if line.product.sku != sku]
        if len(self.lines) == before:
            raise KeyError(f"{sku!r} is not in the cart")

    @property
    def units(self) -> int:
        return sum(line.quantity for line in self.lines)

    @property
    def subtotal_cents(self) -> int:
        return sum(line.total_cents for line in self.lines)

    def skus(self) -> list[str]:
        return [line.product.sku for line in self.lines]
