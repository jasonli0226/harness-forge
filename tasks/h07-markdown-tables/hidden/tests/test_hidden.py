import pytest

from mdtable import TableError, parse_table, split_row


def test_escaped_backslash():
    assert split_row(r"| C:\\Temp | ok |") == ["C:\\Temp", "ok"]


def test_escaped_backslash_before_delimiter():
    assert split_row(r"| dir\\| next |") == ["dir\\", "next"]


def test_escaped_pipe_without_outer_pipes():
    assert split_row(r"x \| y | z") == ["x | y", "z"]


def test_table_with_escaped_pipes():
    text = "\n".join([
        r"| Operator | Meaning |",
        r"|:--------:|--------:|",
        r"| `a \| b` | either a or b |",
        r"| `a \|\| b` | logical or |",
    ])
    table = parse_table(text)
    assert table.align == ["center", "right"]
    assert table.column("Operator") == ["`a | b`", "`a || b`"]
    assert table.column("Meaning") == ["either a or b", "logical or"]


def test_cell_count_mismatch_still_detected():
    text = "| a | b |\n|---|---|\n| 1 \\| 2 |\n"
    with pytest.raises(TableError):
        parse_table(text)


def test_plain_rows_unchanged():
    assert split_row("|  a |b|  c  |") == ["a", "b", "c"]
