"""HR administration: users, balance adjustments, holidays (SPEC §2, §3, §7)."""

from datetime import date

import pytest

from tests.api.conftest import Org
from tests.api.helpers import ADVANCE, LEAVE, error_code, get, ok, post_advance, post_leave
from tests.factories import auth_header

NEW_USER = {
    "email": "Yeni.Kisi@Example.com",
    "full_name": "Yeni Kişi",
    "password": "Guclu-Parola-1",
    "role": "EMPLOYEE",
    "hire_date": "2025-03-01",
}


def patch(client, actor, user_id, body):
    return client.patch(f"/api/users/{user_id}", json=body, headers=auth_header(actor))


def post(client, actor, url, body):
    return client.post(url, json=body, headers=auth_header(actor))


# ---------------------------------------------------------------- users


@pytest.mark.parametrize("who", ["employee", "manager"])
def test_user_admin_is_hr_only(client, org: Org, who):
    actor = getattr(org, who)
    assert get(client, actor, "/api/users").status_code == 403
    assert post(client, actor, "/api/users", NEW_USER).status_code == 403
    assert patch(client, actor, org.peer.id, {"full_name": "X Y"}).status_code == 403


def test_hr_creates_a_user_who_can_then_log_in(client, org: Org):
    created = ok(
        post(client, org.hr, "/api/users", {**NEW_USER, "manager_id": org.manager.id}), 201
    )

    assert created["email"] == "yeni.kisi@example.com"
    assert created["manager"]["id"] == org.manager.id
    login = client.post(
        "/api/auth/login", json={"email": "yeni.kisi@example.com", "password": "Guclu-Parola-1"}
    )
    assert login.status_code == 200


def test_duplicate_email_is_rejected_case_insensitively(client, org: Org):
    ok(post(client, org.hr, "/api/users", NEW_USER), 201)
    dup = post(client, org.hr, "/api/users", {**NEW_USER, "email": "YENI.KISI@example.com"})
    assert error_code(dup, 409) == "email_taken"


@pytest.mark.parametrize("bad_manager", ["peer", "missing"])
def test_manager_must_be_an_active_manager_or_hr(client, org: Org, bad_manager):
    manager_id = org.peer.id if bad_manager == "peer" else 999999
    response = post(client, org.hr, "/api/users", {**NEW_USER, "manager_id": manager_id})
    assert error_code(response, 422) == "invalid_manager"


def test_manager_chain_cannot_form_a_cycle(client, org: Org):
    ok(patch(client, org.hr, org.hr2.id, {"manager_id": org.manager.id}))

    cycle = patch(client, org.hr, org.manager.id, {"manager_id": org.hr2.id})

    assert error_code(cycle, 422) == "manager_cycle"


def test_user_cannot_be_their_own_manager(client, org: Org):
    assert error_code(
        patch(client, org.hr, org.manager.id, {"manager_id": org.manager.id}), 422
    ) == ("manager_cycle")


def test_removing_a_manager_hands_waiting_requests_to_hr(client, org: Org):
    leave = ok(post_leave(client, org.employee, date(2026, 12, 14), date(2026, 12, 15)), 201)
    advance = ok(post_advance(client, org.employee), 201)

    ok(patch(client, org.hr, org.employee.id, {"manager_id": None}))

    assert ok(get(client, org.hr, f"{LEAVE}/{leave['id']}"))["status"] == "PENDING_HR"
    assert ok(get(client, org.hr, f"{ADVANCE}/{advance['id']}"))["status"] == "PENDING_HR"
    assert ok(get(client, org.hr, f"{LEAVE}/{leave['id']}"))["actions"]["can_decide"] is True


def test_changing_manager_moves_the_decision_to_the_new_manager(client, org: Org):
    leave = ok(post_leave(client, org.employee, date(2026, 12, 14), date(2026, 12, 15)), 201)

    ok(patch(client, org.hr, org.employee.id, {"manager_id": org.other_manager.id}))

    url = f"{LEAVE}/{leave['id']}"
    assert ok(get(client, org.other_manager, url))["actions"]["can_decide"] is True
    assert get(client, org.manager, url).status_code == 403


@pytest.mark.parametrize("change", [{"is_active": False}, {"role": "EMPLOYEE"}])
def test_manager_with_active_reports_cannot_be_deactivated_or_demoted(client, org: Org, change):
    assert error_code(patch(client, org.hr, org.manager.id, change), 409) == "has_active_reports"


@pytest.mark.parametrize("manager_change", [{"is_active": False}, {"role": "EMPLOYEE"}])
def test_reactivated_user_cannot_keep_a_manager_who_can_no_longer_approve(
    client, org: Org, manager_change
):
    """Deactivating a manager is allowed once their reports are inactive; reactivating such a report
    must not silently route requests to someone who cannot approve them (SPEC §3)."""
    ok(patch(client, org.hr, org.outsider.id, {"is_active": False}))
    ok(patch(client, org.hr, org.other_manager.id, manager_change))

    res = patch(client, org.hr, org.outsider.id, {"is_active": True})
    assert error_code(res, 422) == "invalid_manager"

    # Reactivating together with a valid new manager works.
    body = {"is_active": True, "manager_id": org.manager.id}
    assert ok(patch(client, org.hr, org.outsider.id, body))["manager_id"] == org.manager.id


@pytest.mark.parametrize("change", [{"is_active": False}, {"role": "MANAGER"}])
def test_the_last_active_hr_cannot_be_deactivated_or_demoted(client, org: Org, change):
    """Without an active HR every PENDING_HR request is stuck and nobody can fix it (SPEC §3)."""
    ok(patch(client, org.hr, org.hr2.id, change))  # another HR still remains: allowed
    assert error_code(patch(client, org.hr, org.hr.id, change), 409) == "last_active_hr"


def test_inactive_hr_does_not_count_as_remaining_hr(client, org: Org):
    ok(patch(client, org.hr, org.hr2.id, {"is_active": False}))
    ok(patch(client, org.hr, org.hr2.id, {"role": "EMPLOYEE"}))  # demoting an inactive HR is fine
    assert error_code(patch(client, org.hr, org.hr.id, {"role": "EMPLOYEE"}), 409) == (
        "last_active_hr"
    )


def test_deactivated_user_loses_access(client, org: Org):
    ok(patch(client, org.hr, org.peer.id, {"is_active": False}))
    assert get(client, org.peer, "/api/me/balance").status_code == 401


def test_required_fields_cannot_be_nulled(client, org: Org):
    assert error_code(patch(client, org.hr, org.peer.id, {"full_name": None}), 422) == (
        "invalid_value"
    )


def test_patch_only_changes_sent_fields(client, org: Org):
    updated = ok(patch(client, org.hr, org.employee.id, {"full_name": "Yeni Ad"}))
    assert updated["full_name"] == "Yeni Ad"
    assert updated["manager_id"] == org.manager.id  # untouched


# ---------------------------------------------------------------- balance adjustments


def test_hr_adjustment_changes_the_balance_and_is_audited(client, org: Org):
    url = f"/api/users/{org.employee.id}/balance-adjustments"
    ok(post(client, org.hr, url, {"days": -10, "note": "Önceki sistemden devir"}), 201)

    assert ok(get(client, org.employee, "/api/me/balance"))["remaining"] == 80
    history = ok(get(client, org.hr, url))
    assert history[0]["days"] == -10
    assert history[0]["created_by"]["id"] == org.hr.id


@pytest.mark.parametrize(
    ("body", "code"),
    [({"days": 0, "note": "sıfır"}, "invalid_adjustment"), ({"days": 5}, "validation_error")],
)
def test_invalid_adjustments(client, org: Org, body, code):
    url = f"/api/users/{org.employee.id}/balance-adjustments"
    assert error_code(post(client, org.hr, url, body), 422) == code


def test_only_hr_adjusts_balances(client, org: Org):
    url = f"/api/users/{org.employee.id}/balance-adjustments"
    assert post(client, org.manager, url, {"days": 5, "note": "hediye"}).status_code == 403


@pytest.mark.parametrize(
    ("who", "status"), [("employee", 200), ("manager", 200), ("hr", 200), ("other_manager", 403)]
)
def test_who_can_see_a_users_balance(client, org: Org, who, status):
    response = get(client, getattr(org, who), f"/api/users/{org.employee.id}/balance")
    assert response.status_code == status


# ---------------------------------------------------------------- holidays


def test_hr_manages_holidays_and_they_affect_day_counts(client, org: Org):
    preview_url = f"{LEAVE}/preview"
    params = {"start_date": "2026-12-14", "end_date": "2026-12-18"}
    assert ok(get(client, org.employee, preview_url, **params))["working_days"] == 5

    holiday = ok(post(client, org.hr, "/api/holidays", {"date": "2026-12-15", "name": "Test"}), 201)
    assert ok(get(client, org.employee, preview_url, **params))["working_days"] == 4

    dup = post(client, org.hr, "/api/holidays", {"date": "2026-12-15", "name": "Tekrar"})
    assert error_code(dup, 409) == "holiday_exists"

    deleted = client.delete(f"/api/holidays/{holiday['id']}", headers=auth_header(org.hr))
    assert deleted.status_code == 204
    assert ok(get(client, org.employee, preview_url, **params))["working_days"] == 5


def test_everyone_can_list_holidays_but_only_hr_can_change_them(client, org: Org):
    ok(post(client, org.hr, "/api/holidays", {"date": "2027-04-23", "name": "23 Nisan"}), 201)

    listed = ok(get(client, org.employee, "/api/holidays", year=2027))
    assert [h["name"] for h in listed] == ["23 Nisan"]
    assert (
        post(
            client, org.manager, "/api/holidays", {"date": "2027-05-01", "name": "x y"}
        ).status_code
        == 403
    )


@pytest.mark.parametrize("year", [0, 10000, -1])
def test_holiday_year_out_of_range_is_a_validation_error_not_a_crash(client, org: Org, year):
    assert error_code(get(client, org.employee, "/api/holidays", year=year), 422) == (
        "validation_error"
    )
