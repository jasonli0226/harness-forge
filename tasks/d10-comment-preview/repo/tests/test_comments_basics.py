from comments import escape_html, render_preview, truncate


def test_escape_html():
    assert escape_html('<a href="x">') == "&lt;a href=&quot;x&quot;&gt;"


def test_truncate():
    assert truncate("hello brave new world", 12) == "hello brave…"
    assert truncate("short", 12) == "short"


def test_empty_comment():
    assert render_preview("  \n ") == '<p class="preview empty">(no text)</p>'
