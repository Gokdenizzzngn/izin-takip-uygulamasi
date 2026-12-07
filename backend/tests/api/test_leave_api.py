"""Leave request API: SPEC §4 (two-step workflow), §5 (rules), §8 (endpoints, error codes)."""

from datetime import date

import pytest
from sqlalchemy.orm import Session

from app.models import LeaveBalanceAdjustment, PublicHoliday
from tests.api.conftest import TODAY, Org
from tests.api.helpers import LEAVE, act, error_code, get, ok, post_leave
from tests.factories import auth_header

MON, FRI = date(2026, 12, 14), date(2026, 12, 18)  # next week


def balance(client, user) -> dict:
    return ok(get(client, user, "/api/me/balance"))


def approved_leave(client, org: Org, start=MON, end=FRI) -> dict:
    req = ok(post_leave(client, org.employee, start, end), 201)
    ok(act(client, org.manager, LEAVE, req["id"], "approve"))
    return ok(act(client, org.hr, LEAVE, req["id"], "approve"))


# ---------------------------------------------------------------- creation


def test_create_counts_working_days_on_the_server(client, db: Session, org: Org):
    db.add(PublicHoliday(date=date(2026, 12, 16), name="Test tatili"))
    db.flush()

    req = ok(post_leave(client, org.employee, MON, date(2026, 12, 20)), 201)  # Mon..Sun

    assert req["working_days"] == 4  # 5 weekdays - 1 holiday, weekend ignored
    assert req["status"] == "PENDING_MANAGER"
    assert req["user"]["id"] == org.employee.id
    assert req["actions"] == {"can_decide": False, "can_cancel": True}


def test_client_cannot_choose_working_days(client, org: Org):
    body = {
        "leave_type": "ANNUAL",
        "start_date": MON.isoformat(),
        "end_date": FRI.isoformat(),
        "working_days": 1,
    }
    req = ok(client.post(LEAVE, json=body, headers=auth_header(org.employee)), 201)
    assert req["working_days"] == 5


def test_request_of_user_without_manager_starts_at_hr(client, org: Org):
    req = ok(post_leave(client, org.manager, MON, FRI), 201)
    assert req["status"] == "PENDING_HR"


def test_creation_reserves_days_as_pending(client, org: Org):
    ok(post_leave(client, org.employee, MON, FRI), 201)

    b = balance(client, org.employee)
    assert (b["earned"], b["pending"], b["used"]) == (90, 5, 0)
    assert (b["remaining"], b["available"]) == (90, 85)
    assert b["service_years"] == 6


@pytest.mark.parametrize(
    ("start", "end", "code"),
    [
        (FRI, MON, "invalid_date_range"),
        (date(2026, 12, 4), date(2026, 12, 8), "start_in_past"),
        (date(2026, 12, 12), date(2026, 12, 13), "no_working_days"),
        (date(2027, 1, 1), date(2028, 6, 1), "range_too_long"),
    ],
)
def test_invalid_dates_are_rejected(client, org: Org, start, end, code):
    assert error_code(post_leave(client, org.employee, start, end), 422) == code


def test_annual_leave_beyond_balance_is_rejected_but_excuse_is_not(client, org: Org):
    assert error_code(post_leave(client, org.newcomer, MON, FRI), 422) == "insufficient_balance"

    excuse = post_leave(client, org.newcomer, MON, FRI, "EXCUSE", reason="Taşınma")
    assert ok(excuse, 201)["leave_type"] == "EXCUSE"


def test_pending_requests_reduce_what_can_be_requested(client, db: Session, org: Org):
    db.add(LeaveBalanceAdjustment(user_id=org.employee.id, days=-82, note="test"))  # 90 -> 8
    db.flush()

    ok(post_leave(client, org.employee, MON, FRI), 201)  # 5 days, 3 left available
    second = post_leave(client, org.employee, date(2026, 12, 21), date(2026, 12, 24))  # 4 days

    assert error_code(second, 422) == "insufficient_balance"


@pytest.mark.parametrize("leave_type", ["EXCUSE", "UNPAID"])
def test_non_annual_leave_never_touches_the_balance(client, org: Org, leave_type):
    req = ok(post_leave(client, org.employee, MON, FRI, leave_type, reason="Aile"), 201)
    assert balance(client, org.employee)["pending"] == 0

    ok(act(client, org.manager, LEAVE, req["id"], "approve"))
    ok(act(client, org.hr, LEAVE, req["id"], "approve"))

    b = balance(client, org.employee)
    assert (b["used"], b["pending"], b["available"]) == (0, 0, 90)


def test_excuse_leave_requires_a_reason(client, org: Org):
    response = post_leave(client, org.employee, MON, FRI, "UNPAID", reason="   ")
    assert error_code(response, 422) == "reason_required"


def test_overlapping_leave_is_rejected(client, org: Org):
    ok(post_leave(client, org.employee, MON, FRI), 201)
    overlapping = post_leave(client, org.employee, FRI, date(2026, 12, 22))
    assert error_code(overlapping, 409) == "overlapping_request"


def test_cancelled_or_rejected_leave_does_not_block_new_dates(client, org: Org):
    first = ok(post_leave(client, org.employee, MON, FRI), 201)
    ok(act(client, org.employee, LEAVE, first["id"], "cancel"))

    ok(post_leave(client, org.employee, MON, FRI), 201)


# ---------------------------------------------------------------- two-step approval


def test_full_two_step_approval_moves_days_from_pending_to_used(client, org: Org):
    req = ok(post_leave(client, org.employee, MON, FRI), 201)

    after_manager = ok(act(client, org.manager, LEAVE, req["id"], "approve", note="Uygun"))
    assert after_manager["status"] == "PENDING_HR"
    assert after_manager["manager_decided_by"]["id"] == org.manager.id
    assert after_manager["manager_note"] == "Uygun"
    assert after_manager["manager_decided_at"] is not None
    assert balance(client, org.employee)["pending"] == 5

    final = ok(act(client, org.hr, LEAVE, req["id"], "approve"))
    assert final["status"] == "APPROVED"
    assert final["hr_decided_by"]["id"] == org.hr.id

    b = balance(client, org.employee)
    assert (b["used"], b["pending"], b["remaining"], b["available"]) == (5, 0, 85, 85)


@pytest.mark.parametrize("step", ["manager", "hr"])
def test_rejection_requires_a_note_and_releases_the_days(client, org: Org, step):
    req = ok(post_leave(client, org.employee, MON, FRI), 201)
    approver = org.manager
    if step == "hr":
        ok(act(client, org.manager, LEAVE, req["id"], "approve"))
        approver = org.hr

    assert error_code(act(client, approver, LEAVE, req["id"], "reject", note=" "), 422) == (
        "note_required"
    )
    rejected = ok(act(client, approver, LEAVE, req["id"], "reject", note="Yoğun dönem"))

    assert rejected["status"] == "REJECTED"
    assert rejected[f"{step}_note"] == "Yoğun dönem"
    assert balance(client, org.employee)["pending"] == 0
    # The owner sees the reason.
    assert ok(get(client, org.employee, f"{LEAVE}/{req['id']}"))[f"{step}_note"] == "Yoğun dönem"


def test_reject_without_body_is_a_validation_error(client, org: Org):
    req = ok(post_leave(client, org.employee, MON, FRI), 201)
    response = client.post(f"{LEAVE}/{req['id']}/reject", headers=auth_header(org.manager))
    assert error_code(response, 422) == "validation_error"


def test_hr_cannot_skip_the_manager_step(client, org: Org):
    req = ok(post_leave(client, org.employee, MON, FRI), 201)
    assert error_code(act(client, org.hr, LEAVE, req["id"], "approve"), 409) == "not_your_step"


def test_manager_cannot_give_the_final_approval(client, org: Org):
    req = ok(post_leave(client, org.employee, MON, FRI), 201)
    ok(act(client, org.manager, LEAVE, req["id"], "approve"))
    assert error_code(act(client, org.manager, LEAVE, req["id"], "approve"), 409) == "not_your_step"


@pytest.mark.parametrize("who", ["other_manager", "peer", "outsider"])
def test_non_approvers_get_403(client, org: Org, who):
    req = ok(post_leave(client, org.employee, MON, FRI), 201)
    response = act(client, getattr(org, who), LEAVE, req["id"], "approve")
    assert error_code(response, 403) == "not_an_approver"


def test_hr_cannot_approve_own_request_but_another_hr_can(client, org: Org):
    req = ok(post_leave(client, org.hr, MON, FRI), 201)
    assert req["status"] == "PENDING_HR"

    assert error_code(act(client, org.hr, LEAVE, req["id"], "approve"), 403) == "own_request"
    assert ok(act(client, org.hr2, LEAVE, req["id"], "approve"))["status"] == "APPROVED"


def test_decided_request_cannot_be_decided_again(client, org: Org):
    req = approved_leave(client, org)
    assert error_code(act(client, org.hr2, LEAVE, req["id"], "reject", "geç"), 409) == (
        "request_closed"
    )


def test_final_approval_rechecks_balance(client, db: Session, org: Org):
    req = ok(post_leave(client, org.employee, MON, FRI), 201)
    ok(act(client, org.manager, LEAVE, req["id"], "approve"))
    # HR corrects the balance downwards while the request waits.
    db.add(LeaveBalanceAdjustment(user_id=org.employee.id, days=-88, note="düzeltme"))
    db.flush()

    response = act(client, org.hr, LEAVE, req["id"], "approve")

    assert error_code(response, 422) == "insufficient_balance"
    assert ok(get(client, org.hr, f"{LEAVE}/{req['id']}"))["status"] == "PENDING_HR"


def test_decision_on_missing_request_is_404(client, org: Org):
    assert error_code(act(client, org.hr, LEAVE, 999999, "approve"), 404) == "not_found"


# ---------------------------------------------------------------- cancellation


def test_owner_cancels_a_pending_request(client, org: Org):
    req = ok(post_leave(client, org.employee, MON, FRI), 201)

    cancelled = ok(act(client, org.employee, LEAVE, req["id"], "cancel"))

    assert cancelled["status"] == "CANCELLED"
    assert cancelled["cancelled_at"] is not None
    assert balance(client, org.employee)["pending"] == 0


def test_only_the_owner_can_cancel(client, org: Org):
    req = ok(post_leave(client, org.employee, MON, FRI), 201)
    assert error_code(act(client, org.manager, LEAVE, req["id"], "cancel"), 403) == "not_owner"


def test_approved_future_leave_can_be_cancelled_and_days_return(client, org: Org):
    req = approved_leave(client, org)
    assert balance(client, org.employee)["used"] == 5

    ok(act(client, org.employee, LEAVE, req["id"], "cancel"))

    assert balance(client, org.employee)["used"] == 0


def test_approved_leave_starting_today_cannot_be_cancelled(client, org: Org):
    req = approved_leave(client, org, start=TODAY, end=TODAY)
    assert req["actions"]["can_cancel"] is False

    response = act(client, org.employee, LEAVE, req["id"], "cancel")

    assert error_code(response, 409) == "leave_already_started"


# ---------------------------------------------------------------- visibility and listing


@pytest.mark.parametrize(
    ("who", "status"),
    [("employee", 200), ("manager", 200), ("hr", 200), ("other_manager", 403), ("peer", 403)],
)
def test_who_can_see_a_request(client, org: Org, who, status):
    req = ok(post_leave(client, org.employee, MON, FRI), 201)
    assert get(client, getattr(org, who), f"{LEAVE}/{req['id']}").status_code == status


def test_actions_reflect_the_viewer(client, org: Org):
    req = ok(post_leave(client, org.employee, MON, FRI), 201)
    url = f"{LEAVE}/{req['id']}"

    assert ok(get(client, org.manager, url))["actions"] == {"can_decide": True, "can_cancel": False}
    assert ok(get(client, org.hr, url))["actions"] == {"can_decide": False, "can_cancel": False}
    assert ok(get(client, org.employee, url))["actions"] == {
        "can_decide": False,
        "can_cancel": True,
    }


def ids(response) -> set[int]:
    return {r["id"] for r in ok(response)}


def test_list_scopes(client, org: Org):
    mine = ok(post_leave(client, org.employee, MON, FRI), 201)["id"]
    outsider = ok(post_leave(client, org.outsider, MON, FRI), 201)["id"]
    manager_own = ok(post_leave(client, org.manager, MON, FRI), 201)["id"]  # PENDING_HR

    assert ids(get(client, org.employee, LEAVE)) == {mine}
    assert ids(get(client, org.manager, LEAVE, scope="team")) == {mine}
    assert ids(get(client, org.manager, LEAVE, scope="actionable")) == {mine}
    assert ids(get(client, org.other_manager, LEAVE, scope="actionable")) == {outsider}
    assert ids(get(client, org.hr, LEAVE, scope="all")) == {mine, outsider, manager_own}
    # HR acts only on HR-step requests.
    assert ids(get(client, org.hr, LEAVE, scope="actionable")) == {manager_own}
    assert ids(get(client, org.hr, LEAVE, scope="all", status="PENDING_MANAGER")) == {
        mine,
        outsider,
    }


@pytest.mark.parametrize(
    ("who", "scope"), [("employee", "team"), ("employee", "all"), ("manager", "all")]
)
def test_list_scope_permissions(client, org: Org, who, scope):
    assert error_code(get(client, getattr(org, who), LEAVE, scope=scope), 403) == "forbidden"


def test_hr_does_not_see_own_request_as_actionable(client, org: Org):
    own = ok(post_leave(client, org.hr, MON, FRI), 201)["id"]  # PENDING_HR

    assert own not in ids(get(client, org.hr, LEAVE, scope="actionable"))
    assert own in ids(get(client, org.hr2, LEAVE, scope="actionable"))


def test_actionable_list_matches_can_decide(client, org: Org):
    ok(post_leave(client, org.employee, MON, FRI), 201)
    ok(post_leave(client, org.manager, MON, FRI), 201)

    for user in (org.manager, org.hr, org.employee):
        for item in ok(get(client, user, LEAVE, scope="actionable")):
            assert item["actions"]["can_decide"] is True


# ---------------------------------------------------------------- preview


def test_preview_counts_working_days_with_holidays(client, db: Session, org: Org):
    db.add(PublicHoliday(date=date(2026, 12, 18), name="Test"))
    db.flush()
    preview = ok(get(client, org.employee, f"{LEAVE}/preview", start_date=MON, end_date=FRI))
    assert preview["working_days"] == 4


def test_preview_rejects_absurd_ranges(client, org: Org):
    response = get(client, org.employee, f"{LEAVE}/preview", start_date=MON, end_date="9999-12-31")
    assert error_code(response, 422) == "range_too_long"


def test_endpoints_require_authentication(client):
    assert client.get(LEAVE).status_code == 401
    assert client.post(f"{LEAVE}/1/approve").status_code == 401


def test_existing_request_keeps_its_day_count_when_holidays_change(client, org: Org):
    """SPEC §5.2 [V]: working_days is fixed at creation; a later holiday does not rewrite it."""
    created = ok(post_leave(client, org.employee, date(2026, 12, 14), date(2026, 12, 18)), 201)
    assert created["working_days"] == 5
    holiday = {"date": "2026-12-16", "name": "Sonradan eklenen"}
    ok(client.post("/api/holidays", json=holiday, headers=auth_header(org.hr)), 201)

    again = ok(get(client, org.employee, f"{LEAVE}/{created['id']}"))
    assert again["working_days"] == 5
    balance = ok(get(client, org.employee, "/api/me/balance"))
    assert balance["pending"] == 5
