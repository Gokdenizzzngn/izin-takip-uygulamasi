"""Shared route logic for leave and advance requests (same two-step workflow, SPEC §4)."""

from datetime import date

from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.domain.enums import RequestStatus
from app.models import User
from app.services.requests import (
    AnyRequest,
    RequestModel,
    actions_for,
    apply_cancel,
    apply_decision,
    ensure_can_view,
    get_request,
    scoped_query,
)


def serialize[T: BaseModel](schema: type[T], req: AnyRequest, user: User, today: date) -> T:
    # `actions` depends on the viewer, so it is attached per response, not stored.
    req.actions = actions_for(req, user, today)  # type: ignore[union-attr]
    return schema.model_validate(req)


def list_requests[T: BaseModel](
    db: Session,
    model: RequestModel,
    schema: type[T],
    user: User,
    today: date,
    scope: str,
    status: RequestStatus | None,
) -> list[T]:
    stmt = scoped_query(model, user, scope)
    if status is not None:
        stmt = stmt.where(model.status == status)
    return [serialize(schema, r, user, today) for r in db.scalars(stmt)]


def get_one[T: BaseModel](
    db: Session, model: RequestModel, schema: type[T], request_id: int, user: User, today: date
) -> T:
    req = get_request(db, model, request_id)
    ensure_can_view(req, user)
    return serialize(schema, req, user, today)


def decide_one[T: BaseModel](
    db: Session,
    model: RequestModel,
    schema: type[T],
    request_id: int,
    user: User,
    today: date,
    *,
    approve: bool,
    note: str | None,
) -> T:
    req = get_request(db, model, request_id, lock=True)
    req = apply_decision(db, req, user, approve=approve, note=note, today=today)
    db.commit()
    return serialize(schema, req, user, today)


def cancel_one[T: BaseModel](
    db: Session, model: RequestModel, schema: type[T], request_id: int, user: User, today: date
) -> T:
    req = get_request(db, model, request_id, lock=True)
    req = apply_cancel(db, req, user, today)
    db.commit()
    return serialize(schema, req, user, today)
