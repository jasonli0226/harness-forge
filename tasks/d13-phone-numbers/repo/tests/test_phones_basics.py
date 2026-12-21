import pytest

from phones import InvalidNumber, format_display, normalize


def test_national_number_with_spaces():
    assert normalize("555 123 4567") == "+15551234567"


def test_display_format():
    assert format_display("+15551234567") == "+1 (555) 123-4567"


def test_garbage_rejected():
    with pytest.raises(InvalidNumber):
        normalize("12345")
