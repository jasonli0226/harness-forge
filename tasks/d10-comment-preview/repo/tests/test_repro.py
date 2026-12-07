from comments import render_preview


def test_preview_of_comment_with_ampersand():
    html = render_preview("AT&T outage again", 6)
    assert html == '<p class="preview">AT&amp;T…</p>'
