"""Query strings: 'a=1&b=2&b=3' <-> {'a': ['1'], 'b': ['2', '3']}."""

from __future__ import annotations

from urlkit.codec import percent_decode, percent_encode

PAIR_SEP = "&"
KV_SEP = "="


def parse_query(query: str) -> dict[str, list[str]]:
    """Parse a query string. Repeated keys collect their values in order.

    A key without '=' gets an empty value. Empty pairs are skipped.
    """
    params: dict[str, list[str]] = {}
    decoded = percent_decode(query.lstrip("?"))
    for pair in decoded.split(PAIR_SEP):
        if not pair:
            continue
        key, _, value = pair.partition(KV_SEP)
        params.setdefault(key, []).append(value)
    return params


def build_query(params: dict[str, list[str] | str]) -> str:
    """Inverse of parse_query; a plain string value counts as one value."""
    pairs = []
    for key, values in params.items():
        if isinstance(values, str):
            values = [values]
        for value in values:
            pairs.append(f"{percent_encode(key)}{KV_SEP}{percent_encode(value)}")
    return PAIR_SEP.join(pairs)
