"""Small pagination helpers."""


def paginate(items, page, size):
    """Return the items on the given 1-based page."""
    start = page * size
    return list(items[start:start + size])
