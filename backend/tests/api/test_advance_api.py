"""Advance request API: SPEC §4 (shared two-step workflow) and §6."""

import pytest

from tests.api.conftest import Org
from tests.api.helpers import ADVANCE, act, error_code, get, ok, post_advance


def test_create_and_full_approval(client, org: Org):
    req = ok(post_advance(client, org.employee, "2500.50"), 201)
    assert req["status"] == "PENDING_MANAGER"
    assert req["amount"] == "2500.50"  # Decimal is serialized exactly, never as a float
    assert req["currency"] == "TRY"

    assert ok(act(client, org.manager, ADVANCE, req["id"], "approve"))["status"] == "PENDING_HR"
    final = ok(act(client, org.hr, ADVANCE, req["id"], "approve"))
    assert final["status"] == "APPROVED"
    assert final["hr_decided_by"]["id"] == org.hr.id


def test_manager_rejection_with_note_is_visible_to_owner(client, org: Org):
    req = ok(post_advance(client, org.employee), 201)
    ok(act(client, org.manager, ADVANCE, req["id"], "reject", note="Bütçe yok"))

    seen = ok(get(client, org.employee, f"{ADVANCE}/{req['id']}"))
    assert (seen["status"], seen["manager_note"]) == ("REJECTED", "Bütçe yok")


@pytest.mark.parametrize("amount", ["0", "-5", "100000.01", "10.001"])
def test_invalid_amounts(client, org: Org, amount):
    assert error_code(post_advance(client, org.employee, amount), 422) == "invalid_amount"


@pytest.mark.parametrize("amount", ["NaN", "Infinity", "abc"])
def test_non_numeric_amounts_fail_validation(client, org: Org, amount):
    assert error_code(post_advance(client, org.employee, amount), 422) == "validation_error"


def test_reason_is_required(client, org: Org):
    assert error_code(post_advance(client, org.employee, reason="  "), 422) == "reason_required"


def test_only_one_pending_advance_at_a_time(client, org: Org):
    first = ok(post_advance(client, org.employee), 201)
    assert error_code(post_advance(client, org.employee), 409) == "pending_advance_exists"

    ok(act(client, org.manager, ADVANCE, first["id"], "reject", note="hayır"))
    ok(post_advance(client, org.employee), 201)  # allowed again once the first is closed


def test_pending_advance_can_be_cancelled_but_approved_cannot(client, org: Org):
    pending = ok(post_advance(client, org.employee), 201)
    assert ok(act(client, org.employee, ADVANCE, pending["id"], "cancel"))["status"] == "CANCELLED"

    req = ok(post_advance(client, org.employee), 201)
    ok(act(client, org.manager, ADVANCE, req["id"], "approve"))
    approved = ok(act(client, org.hr, ADVANCE, req["id"], "approve"))
    assert approved["actions"]["can_cancel"] is False

    assert error_code(act(client, org.employee, ADVANCE, req["id"], "cancel"), 409) == (
        "cannot_cancel"
    )


def test_other_team_manager_cannot_decide(client, org: Org):
    req = ok(post_advance(client, org.employee), 201)
    assert error_code(act(client, org.other_manager, ADVANCE, req["id"], "approve"), 403) == (
        "not_an_approver"
    )


def test_manager_advance_goes_straight_to_hr(client, org: Org):
    req = ok(post_advance(client, org.manager), 201)
    assert req["status"] == "PENDING_HR"
    assert {r["id"] for r in ok(get(client, org.hr, ADVANCE, scope="actionable"))} == {req["id"]}
