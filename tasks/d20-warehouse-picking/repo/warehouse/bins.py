"""Bins and the stock in them."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date

NO_EXPIRY = "--/--"


def expiry_key(text: str) -> tuple[int, int] | str:
    """A sort key for a best-before date written "MM/YY" (e.g. "12/26").

    Keys order dates chronologically, earliest first: "12/26" (December
    2026) sorts before "01/27" (January 2027). `NO_EXPIRY` sorts after every
    real date.
    """
    if text == NO_EXPIRY:
        return "~"
    month, _, year = text.partition("/")
    if not (month.isdigit() and year.isdigit() and len(year) == 2 and 1 <= int(month) <= 12):
        raise ValueError(f"bad best-before date {text!r}")
    return text


def date_key(day: date) -> tuple[int, int] | str:
    """The expiry key of the month containing `day`."""
    return expiry_key(f"{day.month:02d}/{day.year % 100:02d}")


@dataclass
class Bin:
    """One bin location holding one batch of one SKU."""

    location: str
    sku: str
    batch: str
    expiry: str
    quantity: int

    @property
    def aisle(self) -> str:
        return self.location.split("-", 1)[0]

    @property
    def expiry_sort(self) -> tuple[int, int] | str:
        return expiry_key(self.expiry)


class StockRoom:
    """All bins, by location."""

    def __init__(self, bins: list[Bin]):
        self._bins: dict[str, Bin] = {}
        for b in bins:
            if b.location in self._bins:
                raise ValueError(f"two bins at {b.location}")
            self._bins[b.location] = b

    def for_sku(self, sku: str) -> list[Bin]:
        """Bins holding `sku` with stock left, in location order."""
        return sorted((b for b in self._bins.values() if b.sku == sku and b.quantity > 0),
                      key=lambda b: b.location)

    def get(self, location: str) -> Bin:
        return self._bins[location]

    def __iter__(self) -> Iterator[Bin]:
        return iter(sorted(self._bins.values(), key=lambda b: b.location))


def parse_stock(text: str) -> StockRoom:
    """Bins from lines of "location,sku,batch,best-before,quantity".

    Best-before is "MM/YY", or "--/--" for non-perishable stock.
    """
    bins = []
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) != 5:
            raise ValueError(f"stock line {number}: expected 5 fields")
        location, sku, batch, expiry, quantity = parts
        expiry_key(expiry)
        if not quantity.isdigit():
            raise ValueError(f"stock line {number}: bad quantity {quantity!r}")
        bins.append(Bin(location, sku, batch, expiry, int(quantity)))
    return StockRoom(bins)
