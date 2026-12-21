"""A book of daily reference rates quoted against one base currency."""

from decimal import ROUND_HALF_EVEN, Decimal

CENT = Decimal("0.01")


class MissingRate(LookupError):
    """Raised when a currency has no rate on the requested day."""


class RateBook:
    """Converts amounts using daily rates quoted against a base currency.

    `fetch(day)` loads the rates for one day: it returns a mapping of
    currency code -> Decimal units of that currency per 1 unit of the base.
    The base itself is implied at 1. Each day's rates are fetched at most
    once and reused afterwards; derived cross rates are cached as well.
    """

    def __init__(self, base, fetch):
        self.base = base
        self._fetch = fetch
        self._days = {}
        self._cross = {}

    def rates_for(self, day):
        """Return the rate mapping for `day`, fetching it on first use."""
        if day not in self._days:
            rates = dict(self._fetch(day))
            rates[self.base] = Decimal(1)
            self._days[day] = rates
        return self._days[day]

    def cross_rate(self, src, dst, day):
        """Return the units of `dst` per one unit of `src` on `day`."""
        key = (src, dst)
        if key not in self._cross:
            rates = self.rates_for(day)
            for code in (src, dst):
                if code not in rates:
                    raise MissingRate(f"no {code} rate on {day}")
            self._cross[key] = rates[dst] / rates[src]
        return self._cross[key]

    def convert(self, amount, src, dst, day):
        """Convert a Decimal `amount` from `src` to `dst` using `day`'s rates.

        The result is rounded to cents, half to even.
        """
        amount = Decimal(amount)
        if src == dst:
            return amount.quantize(CENT, ROUND_HALF_EVEN)
        rate = self.cross_rate(src, dst, day)
        return (amount * rate).quantize(CENT, ROUND_HALF_EVEN)
