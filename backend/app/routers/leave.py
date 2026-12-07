from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.clock import get_today
from app.db import get_db
from app.deps import get_current_user
from app.domain.enums import RequestStatus
from app.models import LeaveRequest, User
from app.routers import _requests_common as common
from app.schemas import (
    DecisionBody,
    LeavePreviewOut,
    LeaveRequestCreate,
    LeaveRequestOut,
    Scope,
)
from app.services.requests import create_leave, preview_working_days

router = APIRouter(prefix="/api/leave-requests", tags=["leave"])


@router.get("/preview", response_model=LeavePreviewOut)
def preview(
    start_date: date,
    end_date: date,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> LeavePreviewOut:
    days = preview_working_days(db, start_date, end_date)
    return LeavePreviewOut(start_date=start_date, end_date=end_date, working_days=days)


@router.post("", response_model=LeaveRequestOut, status_code=201)
def create(
    body: LeaveRequestCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    today: date = Depends(get_today),
) -> LeaveRequestOut:
    req = create_leave(
        db,
        user,
        leave_type=body.leave_type,
        start_date=body.start_date,
        end_date=body.end_date,
        reason=body.reason,
        today=today,
    )
    db.commit()
    return common.serialize(LeaveRequestOut, req, user, today)


@router.get("", response_model=list[LeaveRequestOut])
def list_(
    scope: Scope = Query("mine"),
    status: RequestStatus | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    today: date = Depends(get_today),
) -> list[LeaveRequestOut]:
    return common.list_requests(db, LeaveRequest, LeaveRequestOut, user, today, scope, status)


@router.get("/{request_id}", response_model=LeaveRequestOut)
def detail(
    request_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    today: date = Depends(get_today),
) -> LeaveRequestOut:
    return common.get_one(db, LeaveRequest, LeaveRequestOut, request_id, user, today)


@router.post("/{request_id}/approve", response_model=LeaveRequestOut)
def approve(
    request_id: int,
    body: DecisionBody | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    today: date = Depends(get_today),
) -> LeaveRequestOut:
    note = body.note if body else None
    return common.decide_one(
        db, LeaveRequest, LeaveRequestOut, request_id, user, today, approve=True, note=note
    )


@router.post("/{request_id}/reject", response_model=LeaveRequestOut)
def reject(
    request_id: int,
    body: DecisionBody,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    today: date = Depends(get_today),
) -> LeaveRequestOut:
    return common.decide_one(
        db, LeaveRequest, LeaveRequestOut, request_id, user, today, approve=False, note=body.note
    )


@router.post("/{request_id}/cancel", response_model=LeaveRequestOut)
def cancel(
    request_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    today: date = Depends(get_today),
) -> LeaveRequestOut:
    return common.cancel_one(db, LeaveRequest, LeaveRequestOut, request_id, user, today)
