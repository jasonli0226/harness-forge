from wraptext import wrap


def test_text_that_fits_stays_on_one_line():
    assert wrap("hello world", 11) == ["hello world"]
