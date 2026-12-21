"""Merging subscriber lists."""

from subscribers.emails import InvalidAddress, canonical


def merge_lists(*lists):
    """Merge address lists, dropping duplicates and invalid addresses.

    Two addresses are duplicates when their canonical forms are equal. The
    first spelling seen is kept, and list order is preserved.
    """
    seen = set()
    merged = []
    for addresses in lists:
        for address in addresses:
            try:
                key = canonical(address)
            except InvalidAddress:
                continue
            if key not in seen:
                seen.add(key)
                merged.append(address.strip())
    return merged


def count_unique(*lists):
    """Number of distinct subscribers across the lists."""
    return len(merge_lists(*lists))
