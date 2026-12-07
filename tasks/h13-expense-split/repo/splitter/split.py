"""Splitting one expense between people."""

from splitter.allocate import allocate
from splitter.money import CENTS_PER_DOLLAR, parse_amount


def split_expense(amount_text, people, weights=None):
    """Split the amount written in `amount_text` between `people`.

    Returns {person: share in integer cents}. The shares always add up to
    exactly the written amount. `weights` defaults to equal shares.
    """
    if not people:
        raise ValueError("nobody to split between")
    dollars = parse_amount(amount_text)
    cents = int(dollars * CENTS_PER_DOLLAR)
    shares = allocate(cents, weights or [1] * len(people))
    return dict(zip(people, shares))
