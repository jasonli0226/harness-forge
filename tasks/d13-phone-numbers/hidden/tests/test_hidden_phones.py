import pytest

from phones import normalize, same_number


@pytest.mark.parametrize("raw, expected", [
    ("+33 1 23 45 67 89", "+33123456789"),
    ("+64 9 123 4567", "+6491234567"),
    ("+1 (555) 123-4567", "+15551234567"),
    ("(555) 123-4567", "+15551234567"),
    ("555.123.4567", "+15551234567"),
    ("00 33 1 23 45 67 89", "+33123456789"),
])
def test_normalize(raw, expected):
    assert normalize(raw) == expected


def test_same_number_across_prefix_styles():
    assert same_number("+44 20 7946 0958", "0044 20 7946 0958")
    assert not same_number("+64 9 123 4567", "649-123-4567")
