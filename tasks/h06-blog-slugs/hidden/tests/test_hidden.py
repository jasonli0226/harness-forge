from slugs import MAX_LENGTH, slugify, unique_slug


def test_other_accented_letters():
    assert slugify("Señor Ñandú goes to Ångström") == "senor-nandu-goes-to-angstrom"
    assert slugify("Dvořák: Symphony No. 9") == "dvorak-symphony-no-9"


def test_combining_marks():
    assert slugify("Cafe\u0301 au lait") == "cafe-au-lait"
    assert slugify("Noe\u0308l") == "noel"


def test_non_latin_symbols_become_separators():
    assert slugify("C'est l'été — 50% off!") == "c-est-l-ete-50-off"


def test_truncation_keeps_whole_words():
    title = "Élan " * 20
    slug = slugify(title)
    assert len(slug) <= MAX_LENGTH
    assert slug.startswith("elan-elan")
    assert slug.endswith("elan")


def test_unique_slug_with_accents():
    taken = {"creme-brulee", "creme-brulee-2"}
    assert unique_slug("Crème Brûlée", taken) == "creme-brulee-3"


def test_plain_ascii_unchanged():
    assert slugify("  Hello, World!  ") == "hello-world"
