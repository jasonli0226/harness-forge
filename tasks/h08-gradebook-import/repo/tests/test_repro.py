import pytest

from gradebook import Gradebook, ImportFailed, import_csv

CSV = "student,assignment,score\nana,hw1,90\nben,hw1,abc\ncal,hw1,75\n"


def test_bad_line_imports_nothing():
    book = Gradebook()
    with pytest.raises(ImportFailed):
        import_csv(book, CSV)
    assert book.grades() == []
