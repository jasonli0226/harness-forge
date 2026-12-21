from isbn import is_valid, is_valid_isbn10, is_valid_isbn13, normalize, to_isbn10, to_isbn13


def test_unlabelled_isbn10_codes():
    assert normalize("0-306-40615-2") == "0306406152"
    assert is_valid_isbn10("1-56619-909-3")
    assert is_valid_isbn10("3-16-148410-X")
    assert is_valid_isbn10("0 13 110362 8")


def test_labelled_codes():
    assert normalize("ISBN-10: 0-306-40615-2") == "0306406152"
    assert normalize("ISBN 1-56619-909-3") == "1566199093"
    assert is_valid_isbn10("ISBN-10: 3-16-148410-X")
    assert is_valid_isbn13("ISBN-13: 978-0-306-40615-7")
    assert is_valid("isbn 0-8044-2957-x")


def test_lowercase_check_digit():
    assert is_valid_isbn10("080442957x")
    assert normalize("0-8044-2957-x") == "080442957X"


def test_other_characters_make_code_invalid():
    assert not is_valid("0-306-40615-2!")
    assert not is_valid("978-0-306-40615-7a")
    assert not is_valid("ISSN 0306406152")
    assert not is_valid("0-306-40615-2 ISBN")


def test_x_only_as_check_digit():
    assert not is_valid_isbn10("X-306-40615-2")
    assert not is_valid("97803064061X7")


def test_conversions():
    assert to_isbn13("ISBN-10: 0-8044-2957-X") == "9780804429573"
    assert to_isbn13("1-56619-909-3") == "9781566199094"
    assert to_isbn10("ISBN-13: 978-0-306-40615-7") == "0306406152"
