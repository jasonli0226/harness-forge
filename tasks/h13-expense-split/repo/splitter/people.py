"""Who takes part in an expense."""


def person_key(name):
    """The identity of a participant: the name stripped and case-folded.

    "Ann", "ann" and " ANN " are the same person.
    """
    return name.strip().casefold()


def roster(names):
    """Return the participants as they appear on a statement.

    Names are stripped, a person listed more than once (by `person_key`) is
    kept only under their first spelling, and the result is sorted
    alphabetically by `person_key`.
    """
    seen = {}
    for name in names:
        key = person_key(name)
        if not key:
            raise ValueError("empty name")
        seen.setdefault(key, name.strip())
    return [seen[key] for key in sorted(seen)]
