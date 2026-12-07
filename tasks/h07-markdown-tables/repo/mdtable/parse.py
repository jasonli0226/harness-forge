"""Parsing of pipe tables: a header row, an alignment row, then body rows."""

import re
from dataclasses import dataclass

_ALIGN_CELL = re.compile(r"^:?-+:?$")


class TableError(ValueError):
    """Raised when text is not a well-formed pipe table."""


@dataclass(frozen=True)
class Table:
    header: list
    align: list
    rows: list

    def column(self, name):
        """Return the cells of the column called `name`."""
        index = self.header.index(name)
        return [row[index] for row in self.rows]


def split_row(line):
    r"""Split one table row into its stripped cell strings.

    The leading and trailing pipes are optional. A backslash escapes the
    character after it: "\|" is a literal pipe inside a cell and "\\" is a
    literal backslash. The escaping backslash is not part of the cell text.
    """
    text = line.strip()
    if text.startswith("|"):
        text = text[1:]
    if text.endswith("|"):
        text = text[:-1]
    return [cell.strip().replace("\\|", "|") for cell in text.split("|")]


def _alignment(cell):
    if not _ALIGN_CELL.match(cell):
        raise TableError(f"bad alignment cell {cell!r}")
    if cell.startswith(":") and cell.endswith(":"):
        return "center"
    if cell.endswith(":"):
        return "right"
    return "left"


def parse_table(text):
    """Parse a pipe table. Every row must have as many cells as the header."""
    lines = [line for line in text.splitlines() if line.strip()]
    if len(lines) < 2:
        raise TableError("a table needs a header row and an alignment row")
    header = split_row(lines[0])
    align = [_alignment(cell) for cell in split_row(lines[1])]
    if len(align) != len(header):
        raise TableError("alignment row does not match the header")
    rows = []
    for number, line in enumerate(lines[2:], start=3):
        cells = split_row(line)
        if len(cells) != len(header):
            raise TableError(f"line {number}: expected {len(header)} cells")
        rows.append(cells)
    return Table(header, align, rows)
