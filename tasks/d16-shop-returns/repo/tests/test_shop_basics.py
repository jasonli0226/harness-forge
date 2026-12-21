import pytest

from shop import (
    Cart, Coupon, OrderBook, ReturnError, checkout, parse_catalog, refund_for, render_invoice,
    tax_included,
)

CATALOG = parse_catalog("mug,Mug,12.00,kitchen\ntea,Tea,4.50,food\nbook,Atlas,25.00,books\n")


def test_adding_twice_merges_lines():
    cart = Cart(CATALOG)
    cart.add("mug")
    cart.add("mug", 2)
    assert [(l.product.sku, l.quantity) for l in cart.lines] == [("mug", 3)]


def test_bad_price_rejected():
    with pytest.raises(ValueError, match="bad price"):
        parse_catalog("x,X,4.5,food\n")


def test_two_item_order_with_coupon():
    cart = Cart(CATALOG)
    cart.add("book")
    cart.add("tea")
    invoice = checkout(OrderBook(), cart, Coupon("TEN", 10))
    assert (invoice.subtotal_cents, invoice.discount_cents, invoice.total_cents) == (2950, 295, 2655)
    assert render_invoice(invoice).splitlines()[1:3] == ["1. Atlas x1 25.00", "2. Tea x1 4.50"]


def test_refund_without_discount():
    cart = Cart(CATALOG)
    cart.add("mug")
    cart.add("tea")
    assert refund_for(checkout(OrderBook(), cart), [1]) == 1200


def test_refund_rejects_unknown_line():
    cart = Cart(CATALOG)
    cart.add("mug")
    with pytest.raises(ReturnError):
        refund_for(checkout(OrderBook(), cart), [3])


def test_tax_included():
    assert tax_included(1200, "kitchen") == 200
    assert tax_included(2500, "books") == 0
