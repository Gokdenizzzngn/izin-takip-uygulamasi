"""SPEC §5.5 (leave validation) and §6 (advance validation)."""

from datetime import date
from decimal import Decimal

import pytest

from app.domain.enums import LeaveType
from app.domain.errors import InvalidState, RuleViolation
from app.domain.requests import (
    MAX_ADVANCE_AMOUNT,
    ensure_balance_for_approval,
    ranges_overlap,
    validate_date_range,
    validate_new_advance,
    validate_new_leave,
)

TODAY = date(2026, 12, 7)
MON, FRI = date(2026, 12, 14), date(2026, 12, 18)


def leave(**overrides):
    args = {
        "leave_type": LeaveType.ANNUAL,
        "start_date": MON,
        "end_date": FRI,
        "working_days": 5,
        "reason": None,
        "today": TODAY,
        "available_days": 10,
        "has_overlap": False,
    }
    args.update(overrides)
    validate_new_leave(**args)


def code_of(exc_info) -> str:
    return exc_info.value.code


# ---------------------------------------------------------------- leave


def test_valid_annual_leave_passes():
    leave()


def test_leave_may_start_today():
    leave(start_date=TODAY, end_date=TODAY, working_days=1)


def test_end_before_start_is_rejected():
    with pytest.raises(RuleViolation) as exc:
        leave(start_date=FRI, end_date=MON)
    assert code_of(exc) == "invalid_date_range"


def test_date_range_up_to_366_days_is_allowed():
    validate_date_range(date(2027, 1, 1), date(2028, 1, 1))  # 366 days inclusive


def test_date_range_longer_than_366_days_is_rejected():
    # Also protects day-by-day counting from absurd ranges (e.g. year 9999).
    with pytest.raises(RuleViolation) as exc:
        validate_date_range(date(2027, 1, 1), date(2028, 1, 2))
    assert code_of(exc) == "range_too_long"


def test_validate_date_range_rejects_reversed_range():
    with pytest.raises(RuleViolation) as exc:
        validate_date_range(FRI, MON)
    assert code_of(exc) == "invalid_date_range"


def test_leave_in_the_past_is_rejected():
    with pytest.raises(RuleViolation) as exc:
        leave(start_date=date(2026, 12, 4), end_date=date(2026, 12, 8), working_days=3)
    assert code_of(exc) == "start_in_past"


def test_leave_without_working_days_is_rejected():
    with pytest.raises(RuleViolation) as exc:
        leave(start_date=date(2026, 12, 12), end_date=date(2026, 12, 13), working_days=0)
    assert code_of(exc) == "no_working_days"


@pytest.mark.parametrize("leave_type", [LeaveType.EXCUSE, LeaveType.UNPAID])
@pytest.mark.parametrize("reason", [None, "", "  "])
def test_excuse_and_unpaid_leave_need_a_reason(leave_type, reason):
    with pytest.raises(RuleViolation) as exc:
        leave(leave_type=leave_type, reason=reason)
    assert code_of(exc) == "reason_required"


def test_overlapping_leave_is_a_conflict():
    with pytest.raises(InvalidState) as exc:
        leave(has_overlap=True)
    assert code_of(exc) == "overlapping_request"


def test_annual_leave_beyond_available_balance_is_rejected():
    with pytest.raises(RuleViolation) as exc:
        leave(working_days=11, available_days=10)
    assert code_of(exc) == "insufficient_balance"


def test_annual_leave_using_exactly_the_available_balance_passes():
    leave(working_days=10, available_days=10)


@pytest.mark.parametrize("leave_type", [LeaveType.EXCUSE, LeaveType.UNPAID])
def test_non_annual_leave_ignores_balance(leave_type):
    leave(leave_type=leave_type, reason="Taşınma", working_days=5, available_days=0)


def test_balance_check_at_final_approval():
    ensure_balance_for_approval(working_days=5, remaining=5)
    with pytest.raises(RuleViolation) as exc:
        ensure_balance_for_approval(working_days=6, remaining=5)
    assert code_of(exc) == "insufficient_balance"


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        ((date(2026, 12, 1), date(2026, 12, 5)), (date(2026, 12, 5), date(2026, 12, 9)), True),
        ((date(2026, 12, 1), date(2026, 12, 5)), (date(2026, 12, 6), date(2026, 12, 9)), False),
        ((date(2026, 12, 1), date(2026, 12, 31)), (date(2026, 12, 10), date(2026, 12, 11)), True),
        ((date(2026, 12, 10), date(2026, 12, 10)), (date(2026, 12, 1), date(2026, 12, 9)), False),
    ],
)
def test_ranges_overlap_is_inclusive(a, b, expected):
    assert ranges_overlap(*a, *b) is expected
    assert ranges_overlap(*b, *a) is expected


# ---------------------------------------------------------------- advance


def test_valid_advance_passes():
    validate_new_advance(Decimal("2500.50"), "Kira", has_pending=False)
    validate_new_advance(MAX_ADVANCE_AMOUNT, "Kira", has_pending=False)


@pytest.mark.parametrize(
    "amount", [Decimal("0"), Decimal("-1"), Decimal("100000.01"), Decimal("10.001")]
)
def test_invalid_advance_amounts_are_rejected(amount):
    with pytest.raises(RuleViolation) as exc:
        validate_new_advance(amount, "Kira", has_pending=False)
    assert code_of(exc) == "invalid_amount"


@pytest.mark.parametrize("reason", ["", "   "])
def test_advance_needs_a_reason(reason):
    with pytest.raises(RuleViolation) as exc:
        validate_new_advance(Decimal("100"), reason, has_pending=False)
    assert code_of(exc) == "reason_required"


def test_only_one_pending_advance_at_a_time():
    with pytest.raises(InvalidState) as exc:
        validate_new_advance(Decimal("100"), "Kira", has_pending=True)
    assert code_of(exc) == "pending_advance_exists"
