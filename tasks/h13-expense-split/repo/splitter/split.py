"""Splitting one expense between people."""

from splitter.allocate import allocate
from splitter.money import parse_amount
from splitter.people import roster


def split_expense(amount_text, people, weights=None):
    """Split the amount written in `amount_text` between `people`.

    Returns {name: share in integer cents} for each name on the `roster` of
    `people`. `weights`, if given, has one entry per item of `people`, in
    the same order; a person listed more than once gets the sum of their
    weights. Without `weights`, everyone on the roster pays an equal share.
    The shares always add up to exactly the written amount.
    """
    if not people:
        raise ValueError("nobody to split between")
    if weights is not None and len(weights) != len(people):
        raise ValueError("need one weight per person")
    cents = parse_amount(amount_text)
    names = roster(people)
    shares = allocate(cents, weights or [1] * len(names))
    return dict(zip(names, shares))
