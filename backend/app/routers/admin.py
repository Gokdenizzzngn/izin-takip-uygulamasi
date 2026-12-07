"""HR administration: users, balance adjustments, public holidays (SPEC §7, §8)."""

from datetime import date

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import exists, select
from sqlalchemy.orm import Session, selectinload

from app.clock import get_today
from app.db import get_db
from app.deps import get_current_user, require_roles
from app.domain.enums import Role
from app.errors import conflict, forbidden, not_found, unprocessable
from app.models import LeaveBalanceAdjustment, PublicHoliday, User
from app.schemas import (
    AdjustmentCreate,
    AdjustmentOut,
    BalanceOut,
    HolidayCreate,
    HolidayOut,
    UserAdminOut,
    UserCreate,
    UserUpdate,
)
from app.services.balances import balance_for, to_balance_out
from app.services.requests import lock_user
from app.services.users import create_user, get_user, update_user

router = APIRouter(prefix="/api", tags=["admin"])
hr_only = require_roles(Role.HR)


# ---------------------------------------------------------------- users


@router.get("/users", response_model=list[UserAdminOut])
def list_users(db: Session = Depends(get_db), _: User = Depends(hr_only)) -> list[User]:
    stmt = select(User).options(selectinload(User.manager)).order_by(User.full_name)
    return list(db.scalars(stmt))


@router.post("/users", response_model=UserAdminOut, status_code=201)
def create(body: UserCreate, db: Session = Depends(get_db), _: User = Depends(hr_only)) -> User:
    user = create_user(db, body)
    db.commit()
    return user


@router.patch("/users/{user_id}", response_model=UserAdminOut)
def update(
    user_id: int, body: UserUpdate, db: Session = Depends(get_db), _: User = Depends(hr_only)
) -> User:
    user = update_user(db, get_user(db, user_id), body)
    db.commit()
    return user


@router.get("/users/{user_id}/balance", response_model=BalanceOut)
def user_balance(
    user_id: int,
    db: Session = Depends(get_db),
    viewer: User = Depends(get_current_user),
    today: date = Depends(get_today),
) -> BalanceOut:
    user = get_user(db, user_id)
    if not (viewer.role == Role.HR or viewer.id == user.id or user.manager_id == viewer.id):
        raise forbidden()
    return to_balance_out(balance_for(db, user, today), user, today)


@router.get("/users/{user_id}/balance-adjustments", response_model=list[AdjustmentOut])
def list_adjustments(
    user_id: int, db: Session = Depends(get_db), _: User = Depends(hr_only)
) -> list[LeaveBalanceAdjustment]:
    get_user(db, user_id)
    stmt = (
        select(LeaveBalanceAdjustment)
        .options(selectinload(LeaveBalanceAdjustment.created_by))
        .where(LeaveBalanceAdjustment.user_id == user_id)
        .order_by(LeaveBalanceAdjustment.created_at.desc(), LeaveBalanceAdjustment.id.desc())
    )
    return list(db.scalars(stmt))


@router.post("/users/{user_id}/balance-adjustments", response_model=AdjustmentOut, status_code=201)
def add_adjustment(
    user_id: int,
    body: AdjustmentCreate,
    db: Session = Depends(get_db),
    hr: User = Depends(hr_only),
) -> LeaveBalanceAdjustment:
    get_user(db, user_id)
    if body.days == 0:
        raise unprocessable("invalid_adjustment", "Düzeltme 0 gün olamaz.")
    # Same lock as leave creation / final approval: a final approval running concurrently
    # must not check the balance against a snapshot without this adjustment.
    lock_user(db, user_id)
    adj = LeaveBalanceAdjustment(
        user_id=user_id, days=body.days, note=body.note, created_by_id=hr.id
    )
    db.add(adj)
    db.commit()
    db.refresh(adj)
    return adj


# ---------------------------------------------------------------- holidays


@router.get("/holidays", response_model=list[HolidayOut])
def list_holidays(
    year: int | None = Query(None, ge=1, le=9999),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[PublicHoliday]:
    stmt = select(PublicHoliday).order_by(PublicHoliday.date)
    if year is not None:
        stmt = stmt.where(PublicHoliday.date.between(date(year, 1, 1), date(year, 12, 31)))
    return list(db.scalars(stmt))


@router.post("/holidays", response_model=HolidayOut, status_code=201)
def add_holiday(
    body: HolidayCreate, db: Session = Depends(get_db), _: User = Depends(hr_only)
) -> PublicHoliday:
    if db.scalar(select(exists().where(PublicHoliday.date == body.date))):
        raise conflict("holiday_exists", "Bu tarihte zaten bir tatil tanımlı.")
    holiday = PublicHoliday(date=body.date, name=body.name)
    db.add(holiday)
    db.commit()
    db.refresh(holiday)
    return holiday


@router.delete("/holidays/{holiday_id}", status_code=204)
def delete_holiday(
    holiday_id: int, db: Session = Depends(get_db), _: User = Depends(hr_only)
) -> Response:
    holiday = db.get(PublicHoliday, holiday_id)
    if holiday is None:
        raise not_found("Tatil bulunamadı.")
    db.delete(holiday)
    db.commit()
    return Response(status_code=204)
