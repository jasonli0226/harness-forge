"""Stock-keeping units."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Sku:
    """A product. `perishable` items carry a best-before date per batch."""

    code: str
    name: str
    unit_cost_cents: int
    perishable: bool = False


def parse_skus(text: str) -> dict[str, Sku]:
    """SKUs from lines of "code,name,unit cost[,perishable]"; cost like "1.20"."""
    skus: dict[str, Sku] = {}
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) not in (3, 4):
            raise ValueError(f"sku line {number}: expected 3 or 4 fields")
        code, name, cost = parts[:3]
        perishable = len(parts) == 4 and parts[3] == "perishable"
        if len(parts) == 4 and not perishable:
            raise ValueError(f"sku line {number}: unknown flag {parts[3]!r}")
        whole, _, cents = cost.partition(".")
        if not whole.isdigit() or len(cents) != 2 or not cents.isdigit():
            raise ValueError(f"sku line {number}: bad cost {cost!r}")
        if code in skus:
            raise ValueError(f"sku line {number}: duplicate code {code!r}")
        skus[code] = Sku(code, name, int(whole) * 100 + int(cents), perishable)
    return skus
