"""Reading recipes from a simple text format.

A recipe starts with a line "# <name> (serves <n>)", followed by one
ingredient per line as "<quantity> <unit> <item>".
"""

import re

_TITLE = re.compile(r"^#\s*(?P<name>.+?)\s*\(serves\s+(?P<serves>\d+)\)\s*$")


def parse_cookbook(text):
    """Return {name: recipe}. A recipe is a dict with keys "name", "serves"
    and "ingredients", a list of {"item", "qty", "unit"} dicts."""
    book = {}
    current = None
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line:
            continue
        title = _TITLE.match(line)
        if title:
            current = {"name": title["name"], "serves": int(title["serves"]),
                       "ingredients": []}
            book[current["name"]] = current
            continue
        if current is None:
            raise ValueError(f"line {number}: ingredient before any recipe")
        qty, unit, item = line.split(maxsplit=2)
        current["ingredients"].append({"item": item, "qty": float(qty), "unit": unit})
    return book
