import pytest

from billing import Invoice, apply_coupon, to_cents


@pytest.mark.parametrize("amount, cents", [(19.99, 1999), (0.29, 29), (4.10, 410), (1.15, 115), (12, 1200)])
def test_to_cents_exact(amount, cents):
    assert to_cents(amount) == cents


def test_fixed_coupon_amount():
    inv = Invoice("INV-7")
    inv.add_line("Mat", 20.00)
    assert apply_coupon(inv, "WELCOME") == 410
    assert inv.total_display() == "$15.90"


def test_small_coupon_with_tax():
    inv = Invoice("INV-8", tax_rate_pct=10)
    inv.add_line("Tea", 3.50, 2)
    apply_coupon(inv, "SNACK")
    assert inv.total_cents() == 738


def test_rendered_line_amount():
    inv = Invoice("INV-9")
    inv.add_line("Cable", 0.57, 1)
    assert "$0.57" in inv.render().splitlines()[1]
