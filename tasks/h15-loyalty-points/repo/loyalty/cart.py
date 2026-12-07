"""Cart lines and discount codes."""

PERCENT_CODES = {"SAVE10": 10, "SAVE25": 25}
FIXED_CODES = {"FIVEOFF": 500}


def line_total(item):
    """Total for one cart line {"sku", "price_cents", "qty"}."""
    if item["qty"] < 1:
        raise ValueError(f"bad quantity for {item['sku']}")
    return item["price_cents"] * item["qty"]


def apply_discount(subtotal_cents, code=None):
    """Return the order total after the discount `code` (None for no code).

    Percentage codes round the discount down to a whole cent; fixed codes
    never take the total below zero. Unknown codes raise ValueError.
    """
    if code is None:
        return subtotal_cents
    if code in PERCENT_CODES:
        return subtotal_cents - subtotal_cents * PERCENT_CODES[code] // 100
    if code in FIXED_CODES:
        return max(subtotal_cents - FIXED_CODES[code], 0)
    raise ValueError(f"unknown discount code {code!r}")
