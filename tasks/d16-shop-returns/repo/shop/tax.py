"""Value-added tax. Prices are tax-inclusive; invoices show the tax portion."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

VAT_RATES = {"food": Decimal("0.05"), "kitchen": Decimal("0.20"), "books": Decimal("0")}


def tax_included(gross_cents: int, category: str) -> int:
    """The VAT contained in a tax-inclusive amount, rounded half up to a cent."""
    rate = VAT_RATES[category]
    tax = Decimal(gross_cents) * rate / (1 + rate)
    return int(tax.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
