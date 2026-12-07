import pytest

from shop import Item, Order, TooHeavy, quote


def test_slip_for_fresh_order():
    order = Order("B-1")
    order.add(Item("Lamp", 900, 2500))
    order.add(Item("Bulb", 60, 400))
    assert order.packing_slip() == "Order B-1\n1. Lamp\n2. Bulb"


def test_quote_single_box():
    order = Order("B-2")
    order.add(Item("Lamp", 900, 2500))
    order.add(Item("Bulb", 60, 400))
    assert quote(order) == 499 + 120


def test_too_heavy_item():
    order = Order("B-3")
    order.add(Item("Anvil", 9000, 9900))
    with pytest.raises(TooHeavy):
        quote(order)
