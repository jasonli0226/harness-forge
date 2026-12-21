from shop import Cart, Coupon, OrderBook, checkout, order_discount, parse_catalog, refund_for, render_invoice, reorder

CATALOG = parse_catalog("mug,Mug,12.00,kitchen\ntea,Tea,4.50,food\nkettle,Kettle,30.00,kitchen\n")


def _cart():
    cart = Cart(CATALOG)
    for sku in ("mug", "tea", "kettle"):
        cart.add(sku)
    return cart


def test_invoice_lists_lines_in_cart_order():
    text = render_invoice(checkout(OrderBook(), _cart()))
    assert text.splitlines()[1:4] == ["1. Mug x1 12.00", "2. Tea x1 4.50", "3. Kettle x1 30.00"]


def test_checkout_leaves_cart_order_alone():
    cart = _cart()
    checkout(OrderBook(), cart)
    assert cart.skus() == ["mug", "tea", "kettle"]


def test_order_discount_does_not_reorder_lines():
    cart = _cart()
    assert order_discount(cart.lines) == 450
    assert cart.skus() == ["mug", "tea", "kettle"]


def test_reorder_after_checkout_keeps_original_order():
    cart = _cart()
    checkout(OrderBook(), cart)
    assert reorder(cart).skus() == ["mug", "tea", "kettle"]


def test_refund_two_lines_with_coupon_and_multibuy():
    invoice = checkout(OrderBook(), _cart(), Coupon("TEN", 10))
    assert invoice.discount_cents == 450 + 420
    assert refund_for(invoice, [1, 3]) == (1200 - 225) + (3000 - 561)
