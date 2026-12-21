"""Line breaking helpers.

Lines are built greedily: each word goes on the current line if it fits,
otherwise it starts a new line. Words longer than the width are split.
"""

from __future__ import annotations

MIN_WIDTH = 1


def _pieces(word: str, width: int) -> list[str]:
    """Split a word that is longer than `width` into width-sized chunks."""
    if len(word) <= width:
        return [word]
    return [word[i:i + width] for i in range(0, len(word), width)]


def wrap(text: str, width: int) -> list[str]:
    """Wrap `text` into lines of at most `width` characters.

    Runs of whitespace (including newlines) count as a single word separator.
    Blank text gives an empty list.
    """
    if width < MIN_WIDTH:
        raise ValueError(f"width must be at least {MIN_WIDTH}")
    lines: list[str] = []
    current = ""
    for word in text.split():
        for piece in _pieces(word, width):
            if not current:
                current = piece
            elif len(current) + 1 + len(piece) < width:
                current = f"{current} {piece}"
            else:
                lines.append(current)
                current = piece
    if current:
        lines.append(current)
    return lines


def fill(text: str, width: int) -> str:
    """Wrap `text` and join the lines with newlines."""
    return "\n".join(wrap(text, width))


def indent_wrap(text: str, width: int, prefix: str = "> ") -> list[str]:
    """Wrap `text` so that every line, including `prefix`, fits in `width`."""
    inner = width - len(prefix)
    if inner < MIN_WIDTH:
        raise ValueError("prefix leaves no room for text")
    return [prefix + line for line in wrap(text, inner)]


def wrap_paragraphs(text: str, width: int) -> str:
    """Wrap each blank-line separated paragraph on its own."""
    paragraphs = [p for p in text.split("\n\n") if p.strip()]
    return "\n\n".join(fill(p, width) for p in paragraphs)
