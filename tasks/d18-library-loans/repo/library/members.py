"""Library members and borrowing limits."""

from __future__ import annotations

from dataclasses import dataclass

LOAN_LIMITS = {"adult": 10, "child": 5}
MAX_UNPAID_FINES_CENTS = 500


@dataclass
class Member:
    card: str
    name: str
    kind: str = "adult"
    unpaid_fines_cents: int = 0

    def __post_init__(self) -> None:
        if self.kind not in LOAN_LIMITS:
            raise ValueError(f"unknown member kind {self.kind!r}")


def can_borrow(member: Member, current_loans: int) -> tuple[bool, str]:
    """Whether `member` may take one more item, and why not if they may not."""
    if member.unpaid_fines_cents > MAX_UNPAID_FINES_CENTS:
        return False, "unpaid fines over the limit"
    if current_loans >= LOAN_LIMITS[member.kind]:
        return False, "loan limit reached"
    return True, ""
