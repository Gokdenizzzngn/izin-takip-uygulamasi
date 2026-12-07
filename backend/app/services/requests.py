"""Leave and advance request use cases: load state, apply domain rules, persist (SPEC §4-§6)."""

from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import Select, and_, exists, false, or_, select, true
from sqlalchemy.orm import Session, selectinload

from app.domain.enums import PENDING_STATUSES, LeaveType, RequestStatus, Role
from app.domain.errors import DomainError, PermissionDenied
from app.domain.requests import (
    ensure_balance_for_approval,
    validate_date_range,
    validate_new_advance,
    validate_new_leave,
)
from app.domain.workflow import (
    Actor,
    Owner,
    RequestKind,
    Step,
    decide,
    ensure_can_cancel,
    initial_status,
)
from app.domain.working_days import count_working_days
from app.errors import not_found
from app.models import AdvanceRequest, LeaveRequest, User
from app.schemas import RequestActions
from app.services.balances import balance_for, holidays_between

RequestModel = type[LeaveRequest] | type[AdvanceRequest]
AnyRequest = LeaveRequest | AdvanceRequest


def _eager(model: RequestModel):
    return (
        selectinload(model.user),
        selectinload(model.manager_decided_by),
        selectinload(model.hr_decided_by),
    )


# ---------------------------------------------------------------- domain adapters


def actor_of(user: User) -> Actor:
    return Actor(id=user.id, role=user.role)


def owner_of(req: AnyRequest) -> Owner:
    return Owner(id=req.user.id, manager_id=req.user.manager_id)


def kind_of(req: AnyRequest) -> RequestKind:
    return RequestKind.LEAVE if isinstance(req, LeaveRequest) else RequestKind.ADVANCE


def actions_for(req: AnyRequest, user: User, today: date) -> RequestActions:
    """Ask the domain rules what `user` may do now, so the UI never re-implements them."""
    try:
        decide(req.status, actor_of(user), owner_of(req), approve=True, note=None)
        can_decide = True
    except DomainError:
        can_decide = False
    try:
        start = req.start_date if isinstance(req, LeaveRequest) else None
        ensure_can_cancel(user.id, owner_of(req), req.status, kind_of(req), start, today)
        can_cancel = True
    except DomainError:
        can_cancel = False
    return RequestActions(can_decide=can_decide, can_cancel=can_cancel)


# ---------------------------------------------------------------- loading


def lock_user(db: Session, user_id: int) -> None:
    """Serialize balance-affecting writes of one user (create / final approval)."""
    db.execute(select(User.id).where(User.id == user_id).with_for_update())


def get_request(db: Session, model: RequestModel, request_id: int, *, lock: bool = False):
    stmt = select(model).where(model.id == request_id).options(*_eager(model))
    if lock:
        stmt = stmt.with_for_update(of=model).execution_options(populate_existing=True)
    req = db.scalar(stmt)
    if req is None:
        raise not_found("Talep bulunamadı.")
    return req


def ensure_can_view(req: AnyRequest, user: User) -> None:
    """Owner, the owner's manager and HR may see a request (SPEC §8)."""
    if user.id == req.user_id or user.role == Role.HR or req.user.manager_id == user.id:
        return
    raise PermissionDenied("forbidden", "Bu talebi görüntüleme yetkiniz yok.")


def scoped_query(model: RequestModel, user: User, scope: str) -> Select:
    stmt = select(model).join(model.user).options(*_eager(model))
    if scope == "mine":
        cond = model.user_id == user.id
    elif scope == "team":
        if user.role not in (Role.MANAGER, Role.HR):
            raise PermissionDenied("forbidden", "Ekip taleplerini görme yetkiniz yok.")
        cond = User.manager_id == user.id
    elif scope == "all":
        if user.role != Role.HR:
            raise PermissionDenied("forbidden", "Tüm talepleri sadece İK görebilir.")
        cond = true()
    elif scope == "actionable":
        # Exactly the requests `decide` would accept from this user right now.
        manager_step = and_(
            model.status == RequestStatus.PENDING_MANAGER, User.manager_id == user.id
        )
        hr_step = model.status == RequestStatus.PENDING_HR if user.role == Role.HR else false()
        # Nobody decides their own request (SPEC §2).
        cond = and_(or_(manager_step, hr_step), model.user_id != user.id)
    else:  # guarded by the schema Literal
        raise ValueError(scope)
    return stmt.where(cond).order_by(model.created_at.desc(), model.id.desc())


# ---------------------------------------------------------------- decisions


def apply_decision(
    db: Session, req: AnyRequest, user: User, *, approve: bool, note: str | None, today: date
) -> AnyRequest:
    decision = decide(req.status, actor_of(user), owner_of(req), approve=approve, note=note)

    if (
        isinstance(req, LeaveRequest)
        and req.leave_type == LeaveType.ANNUAL
        and decision.new_status == RequestStatus.APPROVED
    ):
        lock_user(db, req.user_id)
        # This request is still PENDING here, so it is not part of `used` yet.
        balance = balance_for(db, req.user, today)
        ensure_balance_for_approval(working_days=req.working_days, remaining=balance.remaining)

    now = datetime.now(UTC)
    if decision.step == Step.MANAGER:
        req.manager_decided_by_id, req.manager_decided_at, req.manager_note = user.id, now, note
    else:
        req.hr_decided_by_id, req.hr_decided_at, req.hr_note = user.id, now, note
    req.status = decision.new_status
    db.flush()
    db.refresh(req)
    return req


def apply_cancel(db: Session, req: AnyRequest, user: User, today: date) -> AnyRequest:
    start = req.start_date if isinstance(req, LeaveRequest) else None
    ensure_can_cancel(user.id, owner_of(req), req.status, kind_of(req), start, today)
    req.status = RequestStatus.CANCELLED
    req.cancelled_at = datetime.now(UTC)
    db.flush()
    return req


# ---------------------------------------------------------------- creation


def preview_working_days(db: Session, start: date, end: date) -> int:
    validate_date_range(start, end)
    return count_working_days(start, end, holidays_between(db, start, end))


def create_leave(
    db: Session,
    user: User,
    *,
    leave_type: LeaveType,
    start_date: date,
    end_date: date,
    reason: str | None,
    today: date,
) -> LeaveRequest:
    lock_user(db, user.id)
    working_days = preview_working_days(db, start_date, end_date)
    has_overlap = db.scalar(
        select(
            exists().where(
                LeaveRequest.user_id == user.id,
                LeaveRequest.status.in_([RequestStatus.APPROVED, *PENDING_STATUSES]),
                LeaveRequest.start_date <= end_date,
                LeaveRequest.end_date >= start_date,
            )
        )
    )
    balance = balance_for(db, user, today)
    validate_new_leave(
        leave_type=leave_type,
        start_date=start_date,
        end_date=end_date,
        working_days=working_days,
        reason=reason,
        today=today,
        available_days=balance.available,
        has_overlap=bool(has_overlap),
    )
    req = LeaveRequest(
        user_id=user.id,
        leave_type=leave_type,
        start_date=start_date,
        end_date=end_date,
        working_days=working_days,
        reason=reason or None,
        status=initial_status(has_manager=user.manager_id is not None),
    )
    db.add(req)
    db.flush()
    return get_request(db, LeaveRequest, req.id)


def create_advance(db: Session, user: User, *, amount: Decimal, reason: str) -> AdvanceRequest:
    lock_user(db, user.id)
    has_pending = db.scalar(
        select(
            exists().where(
                AdvanceRequest.user_id == user.id, AdvanceRequest.status.in_(PENDING_STATUSES)
            )
        )
    )
    validate_new_advance(amount, reason, has_pending=bool(has_pending))
    req = AdvanceRequest(
        user_id=user.id,
        amount=amount,
        reason=reason,
        status=initial_status(has_manager=user.manager_id is not None),
    )
    db.add(req)
    db.flush()
    return get_request(db, AdvanceRequest, req.id)
