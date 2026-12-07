from logscan import search

LOG = "ERROR disk full\nINFO retrying\nINFO ok\n"


def test_match_on_first_line():
    assert search(LOG, "ERROR") == ["1:ERROR disk full"]
