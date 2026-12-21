from comments import render_preview
from comments.preview import render_thread

E = "…"


def wrap(body):
    return f'<p class="preview">{body}</p>'


def test_limit_counts_visible_characters_of_plain_text():
    assert render_preview("hello world", 8) == wrap(f"hello w{E}")


def test_markup_is_cut_before_escaping():
    assert render_preview("<b>bold</b> move", 6) == wrap(f"&lt;b&gt;bo{E}")


def test_several_ampersands():
    assert render_preview("R&D & QA team update", 8) == wrap(f"R&amp;D &amp; Q{E}")


def test_text_that_fits_is_not_cut_even_if_escaping_lengthens_it():
    assert render_preview("a < b", 5) == wrap("a &lt; b")


def test_short_comment_unchanged():
    assert render_preview("Tom & Jerry") == wrap("Tom &amp; Jerry")


def test_thread_previews():
    out = render_thread(["x > y & z", "fine"], 4)
    assert out == wrap(f"x &gt;{E}") + "\n" + wrap("fine")
