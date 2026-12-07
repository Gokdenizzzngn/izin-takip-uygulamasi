from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.clock import get_today
from app.db import get_db
from app.deps import get_current_user
from app.domain.enums import RequestStatus
from app.models import AdvanceRequest, User
from app.routers import _requests_common as common
from app.schemas import AdvanceRequestCreate, AdvanceRequestOut, DecisionBody, Scope
from app.services.requests import create_advance

router = APIRouter(prefix="/api/advance-requests", tags=["advance"])


@router.post("", response_model=AdvanceRequestOut, status_code=201)
def create(
    body: AdvanceRequestCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    today: date = Depends(get_today),
) -> AdvanceRequestOut:
    req = create_advance(db, user, amount=body.amount, reason=body.reason)
    db.commit()
    return common.serialize(AdvanceRequestOut, req, user, today)


@router.get("", response_model=list[AdvanceRequestOut])
def list_(
    scope: Scope = Query("mine"),
    status: RequestStatus | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    today: date = Depends(get_today),
) -> list[AdvanceRequestOut]:
    return common.list_requests(db, AdvanceRequest, AdvanceRequestOut, user, today, scope, status)


@router.get("/{request_id}", response_model=AdvanceRequestOut)
def detail(
    request_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    today: date = Depends(get_today),
) -> AdvanceRequestOut:
    return common.get_one(db, AdvanceRequest, AdvanceRequestOut, request_id, user, today)


@router.post("/{request_id}/approve", response_model=AdvanceRequestOut)
def approve(
    request_id: int,
    body: DecisionBody | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    today: date = Depends(get_today),
) -> AdvanceRequestOut:
    note = body.note if body else None
    return common.decide_one(
        db, AdvanceRequest, AdvanceRequestOut, request_id, user, today, approve=True, note=note
    )


@router.post("/{request_id}/reject", response_model=AdvanceRequestOut)
def reject(
    request_id: int,
    body: DecisionBody,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    today: date = Depends(get_today),
) -> AdvanceRequestOut:
    return common.decide_one(
        db,
        AdvanceRequest,
        AdvanceRequestOut,
        request_id,
        user,
        today,
        approve=False,
        note=body.note,
    )


@router.post("/{request_id}/cancel", response_model=AdvanceRequestOut)
def cancel(
    request_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    today: date = Depends(get_today),
) -> AdvanceRequestOut:
    return common.cancel_one(db, AdvanceRequest, AdvanceRequestOut, request_id, user, today)
