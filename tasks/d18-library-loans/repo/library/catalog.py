"""Items that can be lent."""

from __future__ import annotations

from dataclasses import dataclass

MEDIA_LOAN_DAYS = {"book": 14, "dvd": 3, "magazine": 7}


@dataclass(frozen=True)
class Item:
    barcode: str
    title: str
    media: str

    @property
    def loan_days(self) -> int:
        """Length of a loan of this item, in open days."""
        return MEDIA_LOAN_DAYS[self.media]


def parse_items(text: str) -> dict[str, Item]:
    """Items from lines of "barcode,title,media". Barcodes are unique."""
    items: dict[str, Item] = {}
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) != 3:
            raise ValueError(f"item line {number}: expected 3 fields")
        barcode, title, media = parts
        if media not in MEDIA_LOAN_DAYS:
            raise ValueError(f"item line {number}: unknown media {media!r}")
        if barcode in items:
            raise ValueError(f"item line {number}: duplicate barcode {barcode!r}")
        items[barcode] = Item(barcode, title, media)
    return items
