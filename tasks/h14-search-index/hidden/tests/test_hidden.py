from docsearch import InvertedIndex, search


def make_index():
    index = InvertedIndex()
    index.add(1, "Resetting your password", "Click the reset link. The link expires.")
    index.add(2, "Two-factor login", "Set up two-factor authentication for login.")
    index.add(3, "Billing FAQ", "Why was my card charged twice? Contact billing.")
    index.add(4, "API rate_limits", "Requests over the limit get HTTP 429.")
    return index


def test_punctuation_in_query():
    assert search(make_index(), "password?") == ["Resetting your password"]
    assert search(make_index(), "charged, twice!") == ["Billing FAQ"]


def test_hyphenated_query():
    assert search(make_index(), "Two-Factor") == ["Two-factor login"]


def test_underscore_and_digits():
    assert search(make_index(), "rate_limits 429") == ["API rate_limits"]


def test_ranking_by_score_then_title():
    index = make_index()
    index.add(5, "Login link", "Use the login link.")
    assert search(index, "LOGIN") == ["Login link", "Two-factor login"]


def test_query_without_words():
    assert search(make_index(), " ?! ") == []


def test_mixed_case_multiword():
    assert search(make_index(), "Reset LINK") == ["Resetting your password"]
