from pager import paginate


def test_middle_page():
    assert paginate(list("abcdefg"), 2, 3) == ["d", "e", "f"]


def test_last_partial_page():
    assert paginate(list(range(10)), 3, 4) == [8, 9]


def test_page_past_end_is_empty():
    assert paginate([1, 2, 3], 5, 2) == []
