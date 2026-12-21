import pytest

from urlkit import build_query, parse_query

ROUNDTRIP_CASES = [
    {"q": ["fish&chips"]},
    {"expr": ["a=b"]},
    {"a=b": ["1"]},
    {"k&v": ["x&y=z"], "plain": ["1"]},
    {"note": ["50% + more"]},
    {"tag": ["c++", "c#"]},
]


@pytest.mark.parametrize("params", ROUNDTRIP_CASES)
def test_build_then_parse_roundtrip(params):
    assert parse_query(build_query(params)) == params


def test_encoded_equals_in_key():
    assert parse_query("filter%3Dname=bob") == {"filter=name": ["bob"]}


def test_literal_percent_escape_sequence_survives():
    assert parse_query("raw=%2526") == {"raw": ["%26"]}
