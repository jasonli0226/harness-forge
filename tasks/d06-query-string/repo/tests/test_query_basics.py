from urlkit import parse_query, percent_decode, percent_encode, split_url


def test_repeated_keys():
    assert parse_query("tag=a&tag=b&x=") == {"tag": ["a", "b"], "x": [""]}


def test_codec_roundtrip_unicode():
    assert percent_decode(percent_encode("café au lait")) == "café au lait"


def test_split_url_parts():
    url = split_url("/items?sort=new#top")
    assert (url.path, url.first("sort"), url.fragment) == ("/items", "new", "top")
