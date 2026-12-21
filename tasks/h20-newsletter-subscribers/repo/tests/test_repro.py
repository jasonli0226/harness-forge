from subscribers import merge_lists


def test_dots_matter_outside_gmail():
    merged = merge_lists(["john.smith@acme.io"], ["johnsmith@acme.io"])
    assert merged == ["john.smith@acme.io", "johnsmith@acme.io"]
