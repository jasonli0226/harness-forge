from urlkit import split_url


def test_search_term_with_ampersand():
    url = split_url("/search?q=fish%26chips&page=2")
    assert url.query == {"q": ["fish&chips"], "page": ["2"]}
