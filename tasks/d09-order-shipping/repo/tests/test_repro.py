from shop import Item, Order, quote


def test_packing_slip_keeps_customer_order():
    order = Order("A-77")
    order.add(Item("Mug", 400, 1200))
    order.add(Item("Kettle", 1500, 3900))
    order.add(Item("Spoon", 50, 300))
    quote(order)
    assert order.packing_slip() == "Order A-77\n1. Mug\n2. Kettle\n3. Spoon"
