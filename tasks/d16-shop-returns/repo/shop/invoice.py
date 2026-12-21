"""Invoices."""

from __future__ import annotations

from dataclasses import dataclass

from shop.cart import Cart
from shop.discounts import Coupon, order_discount
from shop.tax import tax_included


@dataclass(frozen=True)
class InvoiceLine:
    sku: str
    name: str
    quantity: int
    unit_cents: int
    total_cents: int
    tax_cents: int


@dataclass(frozen=True)
class Invoice:
    """A finished order.

    `lines` are in the order of the cart they came from. Customers and
    returns refer to a line by its 1-based position on the invoice.
    """

    number: int
    lines: tuple[InvoiceLine, ...]
    subtotal_cents: int
    discount_cents: int

    @property
    def total_cents(self) -> int:
        return self.subtotal_cents - self.discount_cents

    def line(self, position: int) -> InvoiceLine:
        if not 1 <= position <= len(self.lines):
            raise IndexError(f"invoice {self.number} has no line {position}")
        return self.lines[position - 1]


def build_invoice(number: int, cart: Cart, coupon: Coupon | None = None) -> Invoice:
    """An invoice for everything in `cart`. The cart itself is left as it is."""
    if not cart.lines:
        raise ValueError("cannot invoice an empty cart")
    discount = order_discount(cart.lines, coupon)
    lines = tuple(
        InvoiceLine(line.product.sku, line.product.name, line.quantity, line.unit_cents,
                    line.total_cents, tax_included(line.total_cents, line.product.category))
        for line in cart.lines
    )
    return Invoice(number, lines, cart.subtotal_cents, discount)


def _money(cents: int) -> str:
    return f"{cents // 100}.{cents % 100:02d}"


def render_invoice(invoice: Invoice) -> str:
    """Plain-text invoice: one numbered row per line, then the totals."""
    rows = [f"Invoice {invoice.number}"]
    for position, line in enumerate(invoice.lines, start=1):
        rows.append(f"{position}. {line.name} x{line.quantity} {_money(line.total_cents)}")
    rows.append(f"Discount -{_money(invoice.discount_cents)}")
    rows.append(f"Total {_money(invoice.total_cents)}")
    return "\n".join(rows)
