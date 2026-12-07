from isbn import is_valid_isbn10


def test_isbn10_from_old_catalogue():
    assert is_valid_isbn10("0-8044-2957-X")
