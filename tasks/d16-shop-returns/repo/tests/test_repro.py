from shop import Cart, OrderBook, checkout, parse_catalog, refund_for

CATALOG = parse_catalog("mug,Mug,12.00,kitchen\ntea,Tea,4.50,food\nkettle,Kettle,30.00,kitchen\n")


def test_refund_for_returned_tea():
    cart = Cart(CATALOG)
    for sku in ("mug", "tea", "kettle"):
        cart.add(sku)
    invoice = checkout(OrderBook(), cart)
    assert refund_for(invoice, [2]) == 450 - 44
