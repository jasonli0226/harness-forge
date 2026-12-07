"""Reading and writing money amounts."""

import re

_AMOUNT = re.compile(r"^(?P<sign>-?)\$?(?P<units>[0-9][0-9,]*)(\.(?P<frac>[0-9]{1,2}))?$")
CENTS_PER_DOLLAR = 100


def parse_amount(text):
    """Parse an amount such as "12.50", "$1,234.56" or "-3" into integer cents.

    Negative amounts are refunds. At most two decimal places are allowed.
    """
    match = _AMOUNT.match(text.strip())
    if not match:
        raise ValueError(f"not an amount: {text!r}")
    units = int(match["units"].replace(",", ""))
    frac = int((match["frac"] or "0").ljust(2, "0"))
    cents = units * CENTS_PER_DOLLAR + frac
    return -cents if match["sign"] else cents


def format_cents(cents):
    """Format integer cents as "12.50" / "-0.05"."""
    sign = "-" if cents < 0 else ""
    dollars, rest = divmod(abs(cents), CENTS_PER_DOLLAR)
    return f"{sign}{dollars}.{rest:02d}"
