from warehouse import allocate, packing_slip, parse_orders, parse_skus, parse_stock

SKUS = parse_skus("yog,Yoghurt 500g,0.80,perishable\n")
STOCK = """\
A-01,yog,L-B,01/27,10
A-02,yog,L-A,12/26,10
"""


def test_ships_the_batch_that_expires_first():
    order = parse_orders("SO-1,Corner Shop,yog,4\n")[0]
    slip = packing_slip(order, allocate(order, parse_stock(STOCK)), SKUS)
    assert slip.splitlines()[1] == "4 x Yoghurt 500g batch L-A best before 12/26"
