from settings import loads


def test_quoted_hash_followed_by_comment():
    data = loads('[theme]\naccent = "#00ff00"   # brand colour\n')
    assert data["theme"]["accent"] == "#00ff00"


def test_single_quoted_hash():
    assert loads("tag = '#launch'\n")[""]["tag"] == "#launch"


def test_apostrophe_inside_double_quotes():
    data = loads('title = "Tom\'s #1 pick"  # shown on home page\n')
    assert data[""]["title"] == "Tom's #1 pick"


def test_comment_after_unquoted_value_still_removed():
    assert loads("retries = 3 # be gentle\n")[""]["retries"] == 3


def test_quoted_value_with_hash_and_spaces():
    data = loads('[irc]\nchannel = "  #python  "\n')
    assert data["irc"]["channel"] == "  #python  "


def test_full_line_comment_with_quotes_is_ignored():
    data = loads('# say "hi" = hello\nname = x\n')
    assert data[""] == {"name": "x"}
