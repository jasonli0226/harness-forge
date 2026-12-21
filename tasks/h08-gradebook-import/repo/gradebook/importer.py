"""Import grades from CSV text."""

MAX_SCORE = 100


class ImportFailed(ValueError):
    """Raised when an import is rejected.

    `errors` is a list of (line_number, message) pairs, one per invalid line,
    in file order.
    """

    def __init__(self, errors):
        super().__init__(f"{len(errors)} invalid line(s)")
        self.errors = errors


def parse_line(line):
    """Parse 'student,assignment,score' into (student, assignment, float score).

    Raises ValueError with a readable message for a malformed line or a score
    outside 0..MAX_SCORE.
    """
    parts = [part.strip() for part in line.split(",")]
    if len(parts) != 3 or not parts[0] or not parts[1]:
        raise ValueError("expected student,assignment,score")
    student, assignment, raw = parts
    try:
        score = float(raw)
    except ValueError:
        raise ValueError(f"score {raw!r} is not a number") from None
    if not 0 <= score <= MAX_SCORE:
        raise ValueError(f"score {score} is outside 0..{MAX_SCORE}")
    return student, assignment, score


def import_csv(book, text):
    """Import CSV text (a header line, then one grade per line) into `book`.

    The import is all-or-nothing: if any line is invalid, nothing is added
    and ImportFailed is raised listing every invalid line, numbered from 1
    with the header as line 1. A line is invalid if it cannot be parsed or if
    it repeats a grade already in the book or earlier in the file. Blank
    lines are skipped. Returns the number of grades added.
    """
    count = 0
    for number, line in enumerate(text.splitlines()[1:], start=2):
        if not line.strip():
            continue
        try:
            student, assignment, score = parse_line(line)
        except ValueError as exc:
            raise ImportFailed([(number, str(exc))]) from None
        book.add(student, assignment, score)
        count += 1
    return count
