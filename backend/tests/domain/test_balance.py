"""SPEC §5.4: remaining = earned + adjustment - used; available = remaining - pending."""

from datetime import date

from app.domain.balance import compute_balance

HIRE = date(2020, 1, 10)
AS_OF = date(2026, 12, 7)  # 6 completed years -> 90 earned days


def test_new_balance_has_everything_available():
    b = compute_balance(HIRE, AS_OF, used=0, pending=0, adjustment=0)

    assert b.earned == 90
    assert b.remaining == 90
    assert b.available == 90


def test_used_and_pending_reduce_balance_differently():
    b = compute_balance(HIRE, AS_OF, used=10, pending=5, adjustment=0)

    assert b.used == 10
    assert b.pending == 5
    assert b.remaining == 80  # pending does not reduce remaining...
    assert b.available == 75  # ...but it does reduce what can be requested


def test_adjustments_add_or_subtract():
    assert compute_balance(HIRE, AS_OF, used=0, pending=0, adjustment=12).remaining == 102
    assert compute_balance(HIRE, AS_OF, used=0, pending=0, adjustment=-30).remaining == 60


def test_employee_under_one_year_has_nothing_to_request():
    b = compute_balance(date(2026, 5, 4), AS_OF, used=0, pending=0, adjustment=0)

    assert b.earned == 0
    assert b.available == 0


def test_balance_can_go_negative_after_a_negative_adjustment():
    # HR may correct downwards after leave was approved; the numbers must stay honest.
    b = compute_balance(HIRE, AS_OF, used=80, pending=0, adjustment=-20)

    assert b.remaining == -10
    assert b.available == -10
