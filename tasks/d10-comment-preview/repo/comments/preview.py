"""Thread-list previews of comments."""

from __future__ import annotations

from comments.escape import escape_html
from comments.truncate import collapse_whitespace, truncate

DEFAULT_LIMIT = 80
PREVIEW_TEMPLATE = '<p class="preview">{body}</p>'
EMPTY_PREVIEW = '<p class="preview empty">(no text)</p>'


def render_preview(comment: str, limit: int = DEFAULT_LIMIT) -> str:
    """HTML snippet showing at most `limit` characters of the comment's text.

    Whitespace is collapsed first, so line breaks don't eat into the limit.
    """
    text = collapse_whitespace(comment)
    if not text:
        return EMPTY_PREVIEW
    body = truncate(escape_html(text), limit)
    return PREVIEW_TEMPLATE.format(body=body)


def render_thread(comments: list[str], limit: int = DEFAULT_LIMIT) -> str:
    """Previews for a whole thread, one per line."""
    return "\n".join(render_preview(c, limit) for c in comments)
