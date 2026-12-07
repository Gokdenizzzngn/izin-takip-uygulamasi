"""Two-step approval and cancellation rules (SPEC §2, §4)."""

import enum
from dataclasses import dataclass
from datetime import date

from app.domain.enums import RequestStatus, Role
from app.domain.errors import InvalidState, PermissionDenied, RuleViolation


class Step(enum.StrEnum):
    MANAGER = "MANAGER"
    HR = "HR"


class RequestKind(enum.StrEnum):
    LEAVE = "LEAVE"
    ADVANCE = "ADVANCE"


@dataclass(frozen=True)
class Actor:
    """The user performing the action."""

    id: int
    role: Role


@dataclass(frozen=True)
class Owner:
    """The user who created the request."""

    id: int
    manager_id: int | None


@dataclass(frozen=True)
class Decision:
    new_status: RequestStatus
    step: Step


_STEP_FOR_STATUS = {
    RequestStatus.PENDING_MANAGER: Step.MANAGER,
    RequestStatus.PENDING_HR: Step.HR,
}


def initial_status(*, has_manager: bool) -> RequestStatus:
    return RequestStatus.PENDING_MANAGER if has_manager else RequestStatus.PENDING_HR


def _steps_actor_may_decide(actor: Actor, owner: Owner) -> set[Step]:
    steps: set[Step] = set()
    if owner.manager_id is not None and actor.id == owner.manager_id:
        steps.add(Step.MANAGER)
    if actor.role == Role.HR:
        steps.add(Step.HR)
    return steps


def decide(
    status: RequestStatus, actor: Actor, owner: Owner, *, approve: bool, note: str | None
) -> Decision:
    """Validate a decision and return the resulting status.

    403 when the actor is not an approver of this request at all (or it is their own request);
    409 when they are an approver but the request is not at their step.
    """
    if actor.id == owner.id:
        raise PermissionDenied("own_request", "Kendi talebiniz hakkında karar veremezsiniz.")
    allowed = _steps_actor_may_decide(actor, owner)
    if not allowed:
        raise PermissionDenied("not_an_approver", "Bu talep hakkında karar verme yetkiniz yok.")

    step = _STEP_FOR_STATUS.get(status)
    if step is None:
        raise InvalidState("request_closed", "Bu talep sonuçlanmış, karar verilemez.")
    if step not in allowed:
        raise InvalidState("not_your_step", "Talep şu anda sizin onay adımınızda değil.")

    if not approve and not (note and note.strip()):
        raise RuleViolation("note_required", "Reddetme gerekçesi zorunludur.")

    if not approve:
        return Decision(RequestStatus.REJECTED, step)
    if step == Step.MANAGER:
        return Decision(RequestStatus.PENDING_HR, step)
    return Decision(RequestStatus.APPROVED, step)


def ensure_can_cancel(
    actor_id: int,
    owner: Owner,
    status: RequestStatus,
    kind: RequestKind,
    start_date: date | None,
    today: date,
) -> None:
    if actor_id != owner.id:
        raise PermissionDenied("not_owner", "Sadece talep sahibi iptal edebilir.")
    if status in _STEP_FOR_STATUS:
        return
    if status == RequestStatus.APPROVED and kind == RequestKind.LEAVE:
        if start_date is None:
            raise ValueError("start_date is required for leave requests")
        if today < start_date:
            return
        raise InvalidState(
            "leave_already_started",
            "Onaylı izin, başlangıç gününden itibaren iptal edilemez.",
        )
    raise InvalidState("cannot_cancel", "Bu talep iptal edilemez.")
