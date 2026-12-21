from datetime import date

from warehouse import allocate, expiring_by, expiry_key, parse_orders, parse_skus, parse_stock, stock_value_cents, write_offs

SKUS = parse_skus("yog,Yoghurt 500g,0.80,perishable\nbag,Paper bag,0.05\n")
STOCK = """\
A-01,yog,L-B,01/27,10
A-02,yog,L-A,12/26,3
B-01,bag,P-1,--/--,100
"""


def test_expiry_keys_sort_across_years():
    dates = ["01/27", "12/26", "--/--", "03/26"]
    assert sorted(dates, key=expiry_key) == ["03/26", "12/26", "01/27", "--/--"]


def test_allocation_spills_into_next_year_batch():
    plan = allocate(parse_orders("SO-1,Corner Shop,yog,5\n")[0], parse_stock(STOCK))
    assert [(a.batch, a.quantity) for a in plan] == [("L-A", 3), ("L-B", 2)]


def test_expiring_by_december_excludes_next_january():
    assert expiring_by(parse_stock(STOCK), date(2026, 12, 15)) == ["A-02"]


def test_expiring_by_january_lists_december_first():
    assert expiring_by(parse_stock(STOCK), date(2027, 1, 1)) == ["A-02", "A-01"]


def test_december_stock_written_off_in_january():
    assert write_offs(parse_stock(STOCK), date(2027, 1, 10)) == ["A-02"]


def test_stock_value_leaves_out_write_offs():
    assert stock_value_cents(parse_stock(STOCK), SKUS, date(2027, 1, 10)) == 10 * 80 + 100 * 5
