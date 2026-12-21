from subscribers import canonical, count_unique, merge_lists


def test_canonical_keeps_dots_for_other_domains():
    assert canonical("Mary.Ann+promo@Example.ORG") == "mary.ann@example.org"


def test_gmail_dots_still_ignored():
    assert canonical("J.Doe+news@Gmail.com") == "jdoe@gmail.com"
    assert merge_lists(["j.doe@gmail.com"], ["jdoe@gmail.com"]) == ["j.doe@gmail.com"]


def test_googlemail_is_gmail():
    assert canonical("j.doe@googlemail.com") == "jdoe@gmail.com"
    assert count_unique(["j.d.oe@googlemail.com", "JDOE@gmail.com"]) == 1


def test_domain_lookalikes_keep_dots():
    assert canonical("a.b@gmail.com.au") == "a.b@gmail.com.au"
    assert canonical("a.b@mygmail.com") == "a.b@mygmail.com"


def test_mixed_merge():
    merged = merge_lists(
        ["ann@example.org", "j.doe@gmail.com", "not-an-address"],
        ["ANN+x@example.org", "jdoe@googlemail.com", "a.nn@example.org"],
    )
    assert merged == ["ann@example.org", "j.doe@gmail.com", "a.nn@example.org"]


def test_dot_in_domain_untouched():
    assert canonical("bob@mail.acme.io") == "bob@mail.acme.io"
