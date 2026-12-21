from billing import Invoice, apply_coupon, format_cents


def test_format_cents():
    assert format_cents(123456) == "$1,234.56"


def test_tax_and_percent_coupon():
    inv = Invoice("INV-1", tax_rate_pct=8)
    inv.add_line("Chair", 50, 2)
    apply_coupon(inv, "tenoff")
    assert inv.total_cents() == 9720


def test_render_has_total_row():
    inv = Invoice("INV-2")
    inv.add_line("Desk", 120)
    assert inv.render().splitlines()[-1].endswith("$120.00")
