from billing import Invoice


def test_invoice_total():
    inv = Invoice("INV-1042")
    inv.add_line("Widget", 19.99, 3)
    assert inv.total_display() == "$59.97"
