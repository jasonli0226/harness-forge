"""Parse GitHub-style Markdown pipe tables."""

from mdtable.parse import Table, TableError, parse_table, split_row

__all__ = ["Table", "TableError", "parse_table", "split_row"]
