import pytest

from warehouse import DuplicateOrder, Warehouse


def test_reserve_and_release():
    wh = Warehouse({"BOLT": 10})
    wh.reserve("o-1", [("BOLT", 4)])
    assert wh.available("BOLT") == 6
    wh.release("o-1")
    assert wh.available("BOLT") == 10


def test_duplicate_order_rejected():
    wh = Warehouse({"BOLT": 10})
    wh.reserve("o-1", [("BOLT", 1)])
    with pytest.raises(DuplicateOrder):
        wh.reserve("o-1", [("BOLT", 1)])


def test_ship_returns_lines():
    wh = Warehouse({"BOLT": 10})
    wh.reserve("o-1", [("BOLT", 2)])
    assert wh.ship("o-1") == [("BOLT", 2)]
    assert wh.shipped == ["o-1"]
