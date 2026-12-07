"""SPEC §2 and §4: two-step manager -> HR approval and cancellation rules."""

from datetime import date

import pytest

from app.domain.enums import RequestStatus as S
from app.domain.enums import Role
from app.domain.errors import InvalidState, PermissionDenied, RuleViolation
from app.domain.workflow import (
    Actor,
    Owner,
    RequestKind,
    Step,
    decide,
    ensure_can_cancel,
    initial_status,
)

MANAGER = Actor(id=10, role=Role.MANAGER)
HR = Actor(id=20, role=Role.HR)
OTHER_MANAGER = Actor(id=11, role=Role.MANAGER)
OWNER = Owner(id=1, manager_id=10)
TODAY = date(2026, 12, 7)


# ---------------------------------------------------------------- initial status


def test_request_of_user_with_manager_starts_at_manager_step():
    assert initial_status(has_manager=True) == S.PENDING_MANAGER


def test_request_of_user_without_manager_starts_at_hr_step():
    assert initial_status(has_manager=False) == S.PENDING_HR


# ---------------------------------------------------------------- happy paths


def test_manager_approval_moves_request_to_hr():
    d = decide(S.PENDING_MANAGER, MANAGER, OWNER, approve=True, note=None)
    assert (d.new_status, d.step) == (S.PENDING_HR, Step.MANAGER)


def test_hr_approval_is_final():
    d = decide(S.PENDING_HR, HR, OWNER, approve=True, note="iyi tatiller")
    assert (d.new_status, d.step) == (S.APPROVED, Step.HR)


@pytest.mark.parametrize(("status", "actor", "step"), [
    (S.PENDING_MANAGER, MANAGER, Step.MANAGER),
    (S.PENDING_HR, HR, Step.HR),
])  # fmt: skip
def test_rejection_at_either_step_is_final(status, actor, step):
    d = decide(status, actor, OWNER, approve=False, note="Yoğun dönem")
    assert (d.new_status, d.step) == (S.REJECTED, step)


# ---------------------------------------------------------------- who may decide


def test_only_the_owners_own_manager_decides_the_manager_step():
    with pytest.raises(PermissionDenied):
        decide(S.PENDING_MANAGER, OTHER_MANAGER, OWNER, approve=True, note=None)


def test_hr_cannot_skip_the_manager_step():
    with pytest.raises(InvalidState):
        decide(S.PENDING_MANAGER, HR, OWNER, approve=True, note=None)


def test_manager_cannot_decide_the_hr_step():
    with pytest.raises(InvalidState):
        decide(S.PENDING_HR, MANAGER, OWNER, approve=True, note=None)


def test_unrelated_employee_cannot_decide_anything():
    stranger = Actor(id=99, role=Role.EMPLOYEE)
    for status in (S.PENDING_MANAGER, S.PENDING_HR):
        with pytest.raises(PermissionDenied):
            decide(status, stranger, OWNER, approve=True, note=None)


def test_nobody_decides_their_own_request_even_hr():
    hr_owner = Owner(id=20, manager_id=None)
    with pytest.raises(PermissionDenied):
        decide(S.PENDING_HR, HR, hr_owner, approve=True, note=None)


def test_manager_cannot_decide_own_request_routed_to_their_manager():
    owner = Owner(id=10, manager_id=5)
    with pytest.raises(PermissionDenied):
        decide(S.PENDING_MANAGER, MANAGER, owner, approve=True, note=None)


def test_another_hr_user_decides_an_hr_users_request():
    hr_owner = Owner(id=21, manager_id=None)
    assert decide(S.PENDING_HR, HR, hr_owner, approve=True, note=None).new_status == S.APPROVED


def test_hr_user_who_is_also_the_owners_manager_can_decide_both_steps():
    hr_manager = Actor(id=10, role=Role.HR)
    assert (
        decide(S.PENDING_MANAGER, hr_manager, OWNER, approve=True, note=None).step == Step.MANAGER
    )
    assert decide(S.PENDING_HR, hr_manager, OWNER, approve=True, note=None).step == Step.HR


@pytest.mark.parametrize("status", [S.APPROVED, S.REJECTED, S.CANCELLED])
def test_finished_requests_cannot_be_decided(status):
    for actor in (MANAGER, HR):
        with pytest.raises(InvalidState):
            decide(status, actor, OWNER, approve=True, note=None)


@pytest.mark.parametrize("note", [None, "", "   "])
def test_rejection_requires_a_note(note):
    with pytest.raises(RuleViolation) as exc:
        decide(S.PENDING_MANAGER, MANAGER, OWNER, approve=False, note=note)
    assert exc.value.code == "note_required"


# ---------------------------------------------------------------- cancellation


@pytest.mark.parametrize("kind", [RequestKind.LEAVE, RequestKind.ADVANCE])
@pytest.mark.parametrize("status", [S.PENDING_MANAGER, S.PENDING_HR])
def test_owner_can_cancel_pending_requests(kind, status):
    start = date(2026, 12, 1)  # even if the start date already passed
    ensure_can_cancel(1, OWNER, status, kind, start_date=start, today=TODAY)


def test_only_the_owner_can_cancel():
    with pytest.raises(PermissionDenied):
        ensure_can_cancel(MANAGER.id, OWNER, S.PENDING_MANAGER, RequestKind.LEAVE, None, TODAY)


def test_approved_leave_can_be_cancelled_until_the_day_before_it_starts():
    tomorrow = date(2026, 12, 8)
    ensure_can_cancel(1, OWNER, S.APPROVED, RequestKind.LEAVE, start_date=tomorrow, today=TODAY)


@pytest.mark.parametrize("start", [TODAY, date(2026, 12, 1)])
def test_approved_leave_cannot_be_cancelled_on_or_after_start(start):
    with pytest.raises(InvalidState) as exc:
        ensure_can_cancel(1, OWNER, S.APPROVED, RequestKind.LEAVE, start_date=start, today=TODAY)
    assert exc.value.code == "leave_already_started"


def test_cancelling_approved_leave_without_start_date_is_a_programming_error():
    with pytest.raises(ValueError):
        ensure_can_cancel(1, OWNER, S.APPROVED, RequestKind.LEAVE, start_date=None, today=TODAY)


def test_approved_advance_cannot_be_cancelled():
    with pytest.raises(InvalidState):
        ensure_can_cancel(1, OWNER, S.APPROVED, RequestKind.ADVANCE, start_date=None, today=TODAY)


@pytest.mark.parametrize("status", [S.REJECTED, S.CANCELLED])
def test_finished_requests_cannot_be_cancelled(status):
    with pytest.raises(InvalidState):
        ensure_can_cancel(1, OWNER, status, RequestKind.LEAVE, date(2027, 1, 4), TODAY)
