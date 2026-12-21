"""Price feeds for marketplaces."""

from __future__ import annotations

from pricing.book import PriceBook


def _money(cents: int) -> str:
    return f"{cents // 100}.{cents % 100:02d}"


class MarketplaceFeed:
    """A CSV price feed, regenerated only when the price book's version changes.

    Building a feed is slow for a big catalogue, so the last feed text is kept
    and served again while the version is unchanged.
    """

    def __init__(self, book: PriceBook, currency: str = "GBP"):
        if len(currency) != 3 or not currency.isupper():
            raise ValueError("currency must be a 3-letter code")
        self.book = book
        self.currency = currency
        self._text = ""
        self._version = -1
        self.builds = 0

    def text(self) -> str:
        if self._version != self.book.version:
            rows = ["sku,price,currency"]
            rows += [f"{sku},{_money(cents)},{self.currency}"
                     for sku, cents in sorted(self.book.snapshot().items())]
            self._text = "\n".join(rows) + "\n"
            self._version = self.book.version
            self.builds += 1
        return self._text
