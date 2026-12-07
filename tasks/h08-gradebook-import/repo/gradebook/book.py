"""In-memory storage of grades."""


class DuplicateGrade(ValueError):
    """Raised when a student already has a grade for an assignment."""


class Gradebook:
    """Grades keyed by (student, assignment)."""

    def __init__(self):
        self._grades = {}

    def has(self, student, assignment):
        return (student, assignment) in self._grades

    def add(self, student, assignment, score):
        if self.has(student, assignment):
            raise DuplicateGrade(f"{student} already has a grade for {assignment}")
        self._grades[(student, assignment)] = score

    def remove(self, student, assignment):
        del self._grades[(student, assignment)]

    def grades(self):
        """Return all grades as a sorted list of (student, assignment, score)."""
        return sorted((s, a, score) for (s, a), score in self._grades.items())

    def average(self, student):
        scores = [score for (s, _), score in self._grades.items() if s == student]
        return sum(scores) / len(scores) if scores else None
