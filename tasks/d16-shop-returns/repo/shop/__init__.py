"""A small web shop: catalog, cart, checkout and returns."""

from shop.cart import Cart, Line
from shop.catalog import Catalog, Product, parse_catalog
from shop.discounts import Coupon, order_discount
from shop.invoice import Invoice, InvoiceLine, build_invoice, render_invoice
from shop.orders import OrderBook, checkout, reorder
from shop.returns import ReturnError, refund_for
from shop.tax import VAT_RATES, tax_included

__all__ = [
    "Cart", "Catalog", "Coupon", "Invoice", "InvoiceLine", "Line", "OrderBook", "Product",
    "ReturnError", "VAT_RATES", "build_invoice", "checkout", "order_discount", "parse_catalog",
    "refund_for", "render_invoice", "reorder", "tax_included",
]
