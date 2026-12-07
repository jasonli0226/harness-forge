"""Reading and writing money amounts."""

import re

_AMOUNT = re.compile(r"^(?P<sign>-?)\$?(?P<digits>[0-9][0-9,]*(\.[0-9]{1,2})?)$")
CENTS_PER_DOLLAR = 100


def parse_amount(text):
    """Parse an amount such as "12.50", "$1,234.56" or "-3" into dollars.

    Returns a float number of dollars. Negative amounts are refunds.
    """
    match = _AMOUNT.match(text.strip())
    if not match:
        raise ValueError(f"not an amount: {text!r}")
    value = float(match["digits"].replace(",", ""))
    return -value if match["sign"] else value


def format_cents(cents):
    """Format integer cents as "12.50" / "-0.05"."""
    sign = "-" if cents < 0 else ""
    dollars, rest = divmod(abs(cents), CENTS_PER_DOLLAR)
    return f"{sign}{dollars}.{rest:02d}"
