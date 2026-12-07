"""Leave balance (SPEC §5.4)."""

from dataclasses import dataclass
from datetime import date

from app.domain.entitlement import earned_days


@dataclass(frozen=True)
class LeaveBalance:
    earned: int
    adjustment: int
    used: int  # ANNUAL days in APPROVED requests
    pending: int  # ANNUAL days in PENDING_* requests

    @property
    def remaining(self) -> int:
        return self.earned + self.adjustment - self.used

    @property
    def available(self) -> int:
        """What a new request may still use: pending requests already reserve their days."""
        return self.remaining - self.pending


def compute_balance(
    hire_date: date, as_of: date, *, used: int, pending: int, adjustment: int
) -> LeaveBalance:
    return LeaveBalance(
        earned=earned_days(hire_date, as_of),
        adjustment=adjustment,
        used=used,
        pending=pending,
    )
