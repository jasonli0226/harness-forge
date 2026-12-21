from shop import Item, Order, estimate_boxes, pack, quote

MUG = Item("Mug", 400, 1200)
KETTLE = Item("Kettle", 1500, 3900)
SPOON = Item("Spoon", 50, 300)
BOOKS = Item("Books", 4200, 6000)


def make_order():
    order = Order("C-1")
    for item in (MUG, KETTLE, SPOON, BOOKS):
        order.add(item)
    return order


def test_pack_does_not_reorder_its_input():
    items = [MUG, KETTLE, SPOON]
    pack(items, 5000)
    assert items == [MUG, KETTLE, SPOON]


def test_slip_after_estimating_boxes():
    order = make_order()
    assert estimate_boxes(order.lines) == 2
    assert order.packing_slip() == "Order C-1\n1. Mug\n2. Kettle\n3. Spoon\n4. Books"


def test_packing_is_still_first_fit_decreasing():
    boxes = pack([MUG, KETTLE, SPOON, BOOKS], 5000)
    assert boxes == [[BOOKS, MUG, SPOON], [KETTLE]]


def test_quote_value_and_slip():
    order = make_order()
    assert quote(order) == (499 + 5 * 120) + (499 + 2 * 120)
    assert order.lines == [MUG, KETTLE, SPOON, BOOKS]
