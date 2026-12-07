"""Own balance, team overview and manager/HR dashboard (SPEC §7)."""

from datetime import date, timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.clock import get_today
from app.db import get_db
from app.deps import get_current_user, require_roles
from app.domain.enums import PENDING_STATUSES, RequestStatus, Role
from app.domain.working_days import working_days_in_period
from app.models import AdvanceRequest, LeaveRequest, User
from app.schemas import (
    BalanceOut,
    DashboardSummaryOut,
    OnLeaveOut,
    TeamMemberOut,
    UserBrief,
)
from app.services.balances import balance_for, balances_for, holidays_between, to_balance_out
from app.services.requests import scoped_query

router = APIRouter(prefix="/api", tags=["team"])


def team_members(db: Session, user: User) -> list[User]:
    """Managers see their direct reports; HR sees every active user (SPEC §7)."""
    stmt = select(User).where(User.is_active.is_(True)).order_by(User.full_name)
    if user.role != Role.HR:
        stmt = stmt.where(User.manager_id == user.id)
    return list(db.scalars(stmt))


@router.get("/me/balance", response_model=BalanceOut)
def my_balance(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    today: date = Depends(get_today),
) -> BalanceOut:
    return to_balance_out(balance_for(db, user, today), user, today)


@router.get("/team", response_model=list[TeamMemberOut])
def team(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.MANAGER, Role.HR)),
    today: date = Depends(get_today),
) -> list[TeamMemberOut]:
    members = team_members(db, user)
    balances = balances_for(db, members, today)
    return [
        TeamMemberOut(
            user=UserBrief.model_validate(m),
            role=m.role,
            hire_date=m.hire_date,
            balance=to_balance_out(balances[m.id], m, today),
        )
        for m in members
    ]


def _approved_leaves_overlapping(
    db: Session, user_ids: list[int], start: date, end: date
) -> list[LeaveRequest]:
    if not user_ids:
        return []
    return list(
        db.scalars(
            select(LeaveRequest)
            .options(selectinload(LeaveRequest.user))
            .where(
                LeaveRequest.user_id.in_(user_ids),
                LeaveRequest.status == RequestStatus.APPROVED,
                LeaveRequest.start_date <= end,
                LeaveRequest.end_date >= start,
            )
            .order_by(LeaveRequest.start_date)
        )
    )


def _on_leave(leaves: list[LeaveRequest]) -> list[OnLeaveOut]:
    return [
        OnLeaveOut(
            user=UserBrief.model_validate(r.user),
            leave_type=r.leave_type,
            start_date=r.start_date,
            end_date=r.end_date,
        )
        for r in leaves
    ]


@router.get("/dashboard/summary", response_model=DashboardSummaryOut)
def dashboard_summary(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.MANAGER, Role.HR)),
    today: date = Depends(get_today),
) -> DashboardSummaryOut:
    member_ids = [m.id for m in team_members(db, user)]

    def count(stmt) -> int:
        return db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0

    actionable_leave = count(scoped_query(LeaveRequest, user, "actionable"))
    actionable_advance = count(scoped_query(AdvanceRequest, user, "actionable"))

    pending_leave = db.scalar(
        select(func.count()).where(
            LeaveRequest.user_id.in_(member_ids), LeaveRequest.status.in_(PENDING_STATUSES)
        )
    )
    pending_adv_count, pending_adv_total = db.execute(
        select(func.count(), func.coalesce(func.sum(AdvanceRequest.amount), 0)).where(
            AdvanceRequest.user_id.in_(member_ids), AdvanceRequest.status.in_(PENDING_STATUSES)
        )
    ).one()

    month_start = today.replace(day=1)
    month_end = (month_start + timedelta(days=32)).replace(day=1) - timedelta(days=1)
    month_holidays = holidays_between(db, month_start, month_end)
    approved_days = sum(
        working_days_in_period(
            leave.start_date,
            leave.end_date,
            leave.working_days,
            month_start,
            month_end,
            month_holidays,
        )
        for leave in _approved_leaves_overlapping(db, member_ids, month_start, month_end)
    )

    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)

    return DashboardSummaryOut(
        actionable_count=actionable_leave + actionable_advance,
        pending_leave_count=pending_leave or 0,
        pending_advance_count=pending_adv_count,
        pending_advance_total=Decimal(pending_adv_total),
        approved_leave_days_this_month=int(approved_days),
        on_leave_today=_on_leave(_approved_leaves_overlapping(db, member_ids, today, today)),
        on_leave_this_week=_on_leave(
            _approved_leaves_overlapping(db, member_ids, week_start, week_end)
        ),
    )
