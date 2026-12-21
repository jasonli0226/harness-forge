from loyalty import checkout

COFFEE = {"sku": "coffee", "price_cents": 350, "qty": 3}
MUG = {"sku": "mug", "price_cents": 1299, "qty": 1}
BAGEL = {"sku": "bagel", "price_cents": 275, "qty": 2}


def test_percent_discount_reduces_points():
    receipt = checkout([MUG, COFFEE], code="SAVE25")
    assert receipt.total_cents == 1762
    assert receipt.points == 17


def test_fixed_discount_reduces_points():
    receipt = checkout([MUG], code="FIVEOFF")
    assert receipt.total_cents == 799
    assert receipt.points == 7


def test_tier_bonus_on_order_total():
    receipt = checkout([BAGEL, COFFEE], tier="silver")
    assert receipt.total_cents == 1600
    assert receipt.points == 24


def test_many_small_lines():
    items = [{"sku": f"candy{i}", "price_cents": 99, "qty": 1} for i in range(5)]
    receipt = checkout(items, tier="gold", code="SAVE10")
    assert receipt.total_cents == 446
    assert receipt.points == 8


def test_free_order_earns_nothing():
    receipt = checkout([{"sku": "pin", "price_cents": 400, "qty": 1}], code="FIVEOFF")
    assert (receipt.total_cents, receipt.points) == (0, 0)
