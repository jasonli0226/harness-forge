import pytest

from wraptext import wrap


def test_blank_text_gives_no_lines():
    assert wrap("   \n ", 10) == []


def test_long_word_is_split():
    assert wrap("abcdefghij", 4) == ["abcd", "efgh", "ij"]


def test_zero_width_rejected():
    with pytest.raises(ValueError):
        wrap("abc", 0)
