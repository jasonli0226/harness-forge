"""Sale events."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

REGIONS = ("eu", "us", "apac")


@dataclass(frozen=True)
class Sale:
    """One sale: `units` of `sku` for `amount_cents` in total."""

    day: date
    region: str
    sku: str
    units: int
    amount_cents: int


def parse_sales(text: str) -> list[Sale]:
    """Sales from lines of "YYYY-MM-DD,region,sku,units,amount" (amount like "9.99")."""
    sales = []
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) != 5:
            raise ValueError(f"sales line {number}: expected 5 fields")
        day_text, region, sku, units, amount = parts
        if region not in REGIONS:
            raise ValueError(f"sales line {number}: unknown region {region!r}")
        if not units.isdigit() or int(units) == 0:
            raise ValueError(f"sales line {number}: bad units {units!r}")
        whole, _, cents = amount.partition(".")
        if not whole.isdigit() or len(cents) != 2 or not cents.isdigit():
            raise ValueError(f"sales line {number}: bad amount {amount!r}")
        sales.append(Sale(date.fromisoformat(day_text), region, sku, int(units),
                          int(whole) * 100 + int(cents)))
    return sales
