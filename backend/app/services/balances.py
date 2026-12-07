"""Load the numbers the pure balance rules need (SPEC §5.4)."""

from collections import defaultdict
from collections.abc import Iterable
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.domain.balance import LeaveBalance, compute_balance
from app.domain.entitlement import completed_service_years
from app.domain.enums import PENDING_STATUSES, LeaveType, RequestStatus
from app.models import LeaveBalanceAdjustment, LeaveRequest, PublicHoliday, User
from app.schemas import BalanceOut


def holidays_between(db: Session, start: date, end: date) -> set[date]:
    rows = db.scalars(select(PublicHoliday.date).where(PublicHoliday.date.between(start, end)))
    return set(rows)


def balances_for(db: Session, users: Iterable[User], today: date) -> dict[int, LeaveBalance]:
    """Balances for many users with two grouped queries (no N+1)."""
    users = list(users)
    ids = [u.id for u in users]
    if not ids:
        return {}

    used: dict[int, int] = defaultdict(int)
    pending: dict[int, int] = defaultdict(int)
    rows = db.execute(
        select(LeaveRequest.user_id, LeaveRequest.status, func.sum(LeaveRequest.working_days))
        .where(
            LeaveRequest.user_id.in_(ids),
            LeaveRequest.leave_type == LeaveType.ANNUAL,
            LeaveRequest.status.in_([RequestStatus.APPROVED, *PENDING_STATUSES]),
        )
        .group_by(LeaveRequest.user_id, LeaveRequest.status)
    )
    for user_id, status, days in rows:
        target = used if status == RequestStatus.APPROVED else pending
        target[user_id] += int(days)

    adjustments = dict(
        db.execute(
            select(LeaveBalanceAdjustment.user_id, func.sum(LeaveBalanceAdjustment.days))
            .where(LeaveBalanceAdjustment.user_id.in_(ids))
            .group_by(LeaveBalanceAdjustment.user_id)
        ).all()
    )

    return {
        u.id: compute_balance(
            u.hire_date,
            today,
            used=used[u.id],
            pending=pending[u.id],
            adjustment=int(adjustments.get(u.id) or 0),
        )
        for u in users
    }


def balance_for(db: Session, user: User, today: date) -> LeaveBalance:
    return balances_for(db, [user], today)[user.id]


def to_balance_out(balance: LeaveBalance, user: User, today: date) -> BalanceOut:
    return BalanceOut(
        earned=balance.earned,
        adjustment=balance.adjustment,
        used=balance.used,
        pending=balance.pending,
        remaining=balance.remaining,
        available=balance.available,
        service_years=completed_service_years(user.hire_date, today),
    )
