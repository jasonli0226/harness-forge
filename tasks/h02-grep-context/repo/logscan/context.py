"""Group matching lines with their surrounding context lines."""


def context_groups(n_lines, hits, before=0, after=0):
    """Return the line ranges to print for the matching line indexes `hits`.

    Lines are indexed from 0. A hit at index i covers lines i - before through
    i + after, clipped to the lines that exist. Ranges are returned as
    half-open (start, stop) index pairs in ascending order; ranges that
    overlap or touch are merged into a single group, as grep does.
    `hits` must be sorted in ascending order.
    """
    groups = []
    for i in hits:
        start = max(i - before, 1)
        stop = min(i + after + 1, n_lines)
        if groups and start <= groups[-1][1]:
            groups[-1] = (groups[-1][0], max(groups[-1][1], stop))
        else:
            groups.append((start, stop))
    return groups
