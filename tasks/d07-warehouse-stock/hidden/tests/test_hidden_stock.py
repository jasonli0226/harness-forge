import pytest

from warehouse import OutOfStock, UnknownSku, Warehouse


def stock():
    return Warehouse({"BOLT": 100, "NUT": 5, "WASHER": 50})


def test_repeated_sku_lines_exceeding_stock():
    wh = stock()
    with pytest.raises(OutOfStock):
        wh.reserve("o-1", [("NUT", 3), ("NUT", 3)])
    assert wh.available("NUT") == 5


def test_unknown_sku_after_valid_lines():
    wh = stock()
    with pytest.raises(UnknownSku):
        wh.reserve("o-1", [("BOLT", 10), ("WASHER", 5), ("GEAR", 1)])
    assert wh.available("BOLT") == 100
    assert wh.available("WASHER") == 50


def test_bad_quantity_after_valid_line():
    wh = stock()
    with pytest.raises(ValueError):
        wh.reserve("o-1", [("BOLT", 10), ("WASHER", 0)])
    assert wh.available("BOLT") == 100


def test_order_id_reusable_after_failure():
    wh = stock()
    with pytest.raises(OutOfStock):
        wh.reserve("o-1", [("BOLT", 1), ("NUT", 9)])
    wh.reserve("o-1", [("BOLT", 1), ("NUT", 5)])
    assert wh.available("BOLT") == 99
    assert wh.reserved("o-1") == [("BOLT", 1), ("NUT", 5)]


def test_failure_does_not_touch_other_orders():
    wh = stock()
    wh.reserve("o-1", [("BOLT", 30)])
    with pytest.raises(OutOfStock):
        wh.reserve("o-2", [("BOLT", 30), ("NUT", 6)])
    assert wh.available("BOLT") == 70
    wh.release("o-1")
    assert wh.available("BOLT") == 100
