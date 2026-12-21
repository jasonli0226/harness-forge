from slugs import slugify


def test_accents_are_kept_as_letters():
    assert slugify("Crème brûlée recipe") == "creme-brulee-recipe"
