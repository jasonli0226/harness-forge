from versions import latest, newer_than, parse_version, sort_versions


def test_final_release_wins_regardless_of_input_order():
    assert latest(["1.4.0", "1.4.0-rc.1"]) == "1.4.0"


def test_sort_with_prereleases():
    got = sort_versions(["2.0.0", "2.0.0-rc.1", "1.9.9", "2.0.0-beta.2"])
    assert got == ["1.9.9", "2.0.0-beta.2", "2.0.0-rc.1", "2.0.0"]


def test_no_rc_offered_once_final_is_installed():
    assert newer_than("1.4.0", ["1.4.0-rc.1", "1.4.1-rc.1", "1.3.0"]) == ["1.4.1-rc.1"]


def test_rc_users_are_offered_later_rc_and_final():
    assert newer_than("v1.4.0-rc.1", ["1.4.0", "1.4.0-rc.2"]) == ["1.4.0-rc.2", "1.4.0"]


def test_newest_prerelease_can_still_be_latest():
    versions = ["1.5.0-rc.1", "1.4.0"]
    assert latest(versions) == "1.5.0-rc.1"
    assert latest(versions, include_prereleases=False) == "1.4.0"


def test_prerelease_tags_still_parse():
    assert parse_version("2.0.0-beta.2").pre == "beta.2"
    assert str(parse_version("v3.1.0-rc.1")) == "3.1.0-rc.1"
