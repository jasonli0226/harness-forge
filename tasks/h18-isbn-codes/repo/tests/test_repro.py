from isbn import is_valid_isbn10


def test_isbn10_from_old_catalogue():
    assert is_valid_isbn10("0-306-40615-2")
