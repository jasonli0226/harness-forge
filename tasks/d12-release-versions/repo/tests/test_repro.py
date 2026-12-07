from versions import latest


def test_final_release_beats_its_release_candidate():
    assert latest(["1.3.2", "1.4.0-rc.1", "1.4.0"]) == "1.4.0"
