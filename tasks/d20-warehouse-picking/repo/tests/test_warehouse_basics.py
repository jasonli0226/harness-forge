from datetime import date

import pytest

from warehouse import (
    AllocationError, PickStop, allocate, expiring_by, packing_slip, parse_orders, parse_skus,
    parse_stock, pick_route,
)

SKUS = parse_skus("yog,Yoghurt 500g,0.80,perishable\nbag,Paper bag,0.05\n")
STOCK = """\
A-01,yog,L-1,05/26,6
A-02,yog,L-2,03/26,2
B-10,bag,P-1,--/--,500
B-02,bag,P-2,--/--,40
"""


def test_bad_best_before_rejected():
    with pytest.raises(ValueError, match="best-before"):
        parse_stock("A-01,yog,L-1,13/26,1\n")


def test_same_year_batches_ship_earliest_first():
    order = parse_orders("SO-2,Deli,yog,3\n")[0]
    plan = allocate(order, parse_stock(STOCK))
    assert [(a.batch, a.quantity) for a in plan] == [("L-2", 2), ("L-1", 1)]


def test_shortage_takes_nothing():
    stock = parse_stock(STOCK)
    with pytest.raises(AllocationError, match="short 2 x yog"):
        allocate(parse_orders("SO-3,Deli,yog,10\n")[0], stock)
    assert stock.get("A-01").quantity == 6


def test_non_perishable_uses_location_order():
    plan = allocate(parse_orders("SO-4,Deli,bag,50\n")[0], parse_stock(STOCK))
    assert [(a.location, a.quantity) for a in plan] == [("B-02", 40), ("B-10", 10)]


def test_pick_route_walks_slots_upward():
    plan = allocate(parse_orders("SO-5,Deli,bag,50\nSO-5,Deli,yog,1\n")[0], parse_stock(STOCK))
    assert pick_route(plan) == [PickStop("A-02", "yog", 1), PickStop("B-02", "bag", 40),
                                PickStop("B-10", "bag", 10)]


def test_express_slip_header():
    order = parse_orders("SO-6,Deli,bag,1,express\n")[0]
    slip = packing_slip(order, allocate(order, parse_stock(STOCK)), SKUS)
    assert slip.splitlines()[0] == "Order SO-6 for Deli [EXPRESS]"


def test_expiring_same_year():
    assert expiring_by(parse_stock(STOCK), date(2026, 4, 30)) == ["A-02"]
