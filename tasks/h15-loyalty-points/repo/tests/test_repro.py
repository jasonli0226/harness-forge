from loyalty import checkout


def test_points_on_whole_order():
    coffee = {"sku": "coffee", "price_cents": 350, "qty": 1}
    receipt = checkout([coffee, dict(coffee), dict(coffee)])
    assert receipt.total_cents == 1050
    assert receipt.points == 10
