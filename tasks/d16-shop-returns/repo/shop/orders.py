"""Checkout and order history."""

from __future__ import annotations

from shop.cart import Cart
from shop.discounts import Coupon
from shop.invoice import Invoice, build_invoice


class OrderBook:
    """Invoices issued so far, numbered from 1."""

    def __init__(self) -> None:
        self.invoices: list[Invoice] = []

    def next_number(self) -> int:
        return len(self.invoices) + 1

    def record(self, invoice: Invoice) -> None:
        if invoice.number != self.next_number():
            raise ValueError("invoices must be recorded in number order")
        self.invoices.append(invoice)


def checkout(book: OrderBook, cart: Cart, coupon: Coupon | None = None) -> Invoice:
    """Invoice the cart and record it. The cart is not emptied."""
    invoice = build_invoice(book.next_number(), cart, coupon)
    book.record(invoice)
    return invoice


def reorder(cart: Cart) -> Cart:
    """A new cart with the same products and quantities, in the same order."""
    again = Cart(cart.catalog)
    for line in cart.lines:
        again.add(line.product.sku, line.quantity)
    return again
