from logscan import context_groups, search

LINES = [f"line {n}" for n in range(1, 11)]
TEXT = "\n".join(LINES)


def test_before_context_reaches_first_line():
    assert search(TEXT, "line 2$", before=3) == ["1-line 1", "2:line 2"]


def test_context_groups_from_start():
    assert context_groups(5, [0], before=2) == [(0, 1)]
    assert context_groups(5, [1], before=1, after=1) == [(0, 3)]


def test_touching_groups_merge():
    out = search(TEXT, "line [25]$", before=1, after=1)
    assert out == ["1-line 1", "2:line 2", "3-line 3",
                   "4-line 4", "5:line 5", "6-line 6"]


def test_separate_groups_use_separator():
    out = search(TEXT, "line (2|9)$")
    assert out == ["2:line 2", "--", "9:line 9"]


def test_after_context_clipped_at_end():
    assert search(TEXT, "line 10", before=1, after=3) == ["9-line 9", "10:line 10"]


def test_first_and_last_lines():
    out = search(TEXT, "line (1|10)$", ignore_case=True)
    assert out == ["1:line 1", "--", "10:line 10"]
