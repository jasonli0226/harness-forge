from isbn import is_valid, is_valid_isbn10, is_valid_isbn13, normalize, to_isbn13


def test_lowercase_check_digit():
    assert is_valid_isbn10("080442957x")
    assert normalize("0-8044-2957-x") == "080442957X"


def test_separators_still_accepted():
    assert is_valid_isbn13("978-0-306-40615-7")
    assert is_valid_isbn10("0 306 40615 2")
    assert normalize("978 0-306-40615-7") == "9780306406157"


def test_other_characters_make_code_invalid():
    assert not is_valid("0-306-40615-2!")
    assert not is_valid("978-0-306-40615-7a")
    assert not is_valid("ISBN 0306406152")


def test_x_only_as_check_digit():
    assert not is_valid_isbn10("X-306-40615-2")
    assert not is_valid("97803064061X7")


def test_convert_isbn10_with_x():
    assert to_isbn13("0-8044-2957-X") == "9780804429573"
    assert to_isbn13("0-306-40615-2") == "9780306406157"


def test_wrong_check_digit():
    assert not is_valid_isbn10("0-8044-2957-5")
