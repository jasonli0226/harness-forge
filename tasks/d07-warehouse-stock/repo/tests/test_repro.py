import pytest

from warehouse import OutOfStock, Warehouse


def test_failed_order_leaves_stock_alone():
    wh = Warehouse({"BOLT": 100, "NUT": 5})
    with pytest.raises(OutOfStock):
        wh.reserve("o-1", [("BOLT", 20), ("NUT", 10)])
    assert wh.available("BOLT") == 100
