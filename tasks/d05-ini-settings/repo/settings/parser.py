"""Line-oriented parser.

Format:

    # comment
    [section]
    key = value   # trailing comment

Values can be quoted with ' or " to keep spaces or special characters.
Keys before the first section go into the "" (global) section.
"""

from __future__ import annotations

from settings.values import coerce

COMMENT = "#"
GLOBAL_SECTION = ""


class SettingsError(ValueError):
    def __init__(self, lineno: int, message: str) -> None:
        super().__init__(f"line {lineno}: {message}")
        self.lineno = lineno


def strip_comment(line: str) -> str:
    """Remove a trailing comment from a line."""
    return line.split(COMMENT, 1)[0]


def loads(text: str) -> dict[str, dict[str, object]]:
    """Parse settings text into {section: {key: value}}."""
    result: dict[str, dict[str, object]] = {GLOBAL_SECTION: {}}
    section = GLOBAL_SECTION
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = strip_comment(raw).strip()
        if not line:
            continue
        if line.startswith("["):
            if not line.endswith("]") or len(line) < 3:
                raise SettingsError(lineno, f"bad section header {line!r}")
            section = line[1:-1].strip()
            result.setdefault(section, {})
            continue
        key, sep, value = line.partition("=")
        if not sep or not key.strip():
            raise SettingsError(lineno, f"expected 'key = value', got {line!r}")
        result[section][key.strip()] = coerce(value.strip())
    return result
