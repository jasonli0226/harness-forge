import pytest

from gradebook import Gradebook, ImportFailed, import_csv

HEADER = "student,assignment,score\n"


def test_every_invalid_line_is_reported():
    text = HEADER + "ana,hw1,90\nben,hw1,abc\ncal,hw1,75\ndee,hw1,140\n"
    book = Gradebook()
    with pytest.raises(ImportFailed) as info:
        import_csv(book, text)
    assert [number for number, _ in info.value.errors] == [3, 5]
    assert book.grades() == []


def test_existing_grades_survive_a_failed_import():
    book = Gradebook()
    book.add("zoe", "hw0", 88.0)
    with pytest.raises(ImportFailed):
        import_csv(book, HEADER + "ana,hw1,90\nben,hw1\n")
    assert book.grades() == [("zoe", "hw0", 88.0)]


def test_duplicate_of_existing_grade_rejects_whole_file():
    book = Gradebook()
    book.add("ben", "hw1", 70.0)
    with pytest.raises(ImportFailed) as info:
        import_csv(book, HEADER + "ana,hw1,90\nben,hw1,95\n")
    assert [number for number, _ in info.value.errors] == [3]
    assert book.grades() == [("ben", "hw1", 70.0)]


def test_duplicate_within_file():
    book = Gradebook()
    with pytest.raises(ImportFailed) as info:
        import_csv(book, HEADER + "ana,hw1,90\n\nana,hw1,91\n")
    assert [number for number, _ in info.value.errors] == [4]
    assert book.grades() == []


def test_retry_after_fixing_file():
    book = Gradebook()
    with pytest.raises(ImportFailed):
        import_csv(book, HEADER + "ana,hw1,90\nben,hw1,abc\n")
    assert import_csv(book, HEADER + "ana,hw1,90\nben,hw1,80\n") == 2
    assert book.grades() == [("ana", "hw1", 90.0), ("ben", "hw1", 80.0)]


def test_valid_import_counts_rows():
    book = Gradebook()
    assert import_csv(book, HEADER + "ana,hw1,90\n\nben,hw2,0\n") == 2
    assert book.average("ana") == 90.0
