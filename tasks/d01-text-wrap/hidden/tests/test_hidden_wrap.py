from wraptext import fill, indent_wrap, wrap, wrap_paragraphs


def test_lines_that_exactly_fill_the_width():
    assert wrap("aaa bbb ccc ddd", 7) == ["aaa bbb", "ccc ddd"]


def test_no_line_exceeds_width_and_none_is_underfilled():
    text = "the quick brown fox jumps over the lazy dog"
    assert wrap(text, 9) == ["the quick", "brown fox", "jumps", "over the", "lazy dog"]


def test_fill_exact_width():
    assert fill("one two three four", 9) == "one two\nthree\nfour"


def test_indent_wrap_uses_full_width():
    assert indent_wrap("ab cd ef gh", 7) == ["> ab cd", "> ef gh"]


def test_paragraphs_exact_width():
    text = "aa bb cc\n\ndd ee"
    assert wrap_paragraphs(text, 5) == "aa bb\ncc\n\ndd ee"


def test_split_piece_followed_by_word():
    assert wrap("abcdef g", 4) == ["abcd", "ef g"]
