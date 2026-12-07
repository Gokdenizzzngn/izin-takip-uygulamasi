from datetime import date

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import LeaveRequest, LeaveType, PublicHoliday, RequestStatus, Role, User
from app.security import verify_password
from app.seed import DEMO_USERS, PUBLIC_HOLIDAYS, seed_holidays, seed_requests, seed_users
from app.services.balances import balances_for


def test_health_reports_database_ok(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_seed_is_idempotent_and_links_managers(db: Session):
    assert seed_users(db, "pw-123") == len(DEMO_USERS)
    assert seed_holidays(db) == len(PUBLIC_HOLIDAYS)
    db.flush()
    assert seed_users(db, "pw-123") == 0
    assert seed_holidays(db) == 0

    employee = db.scalar(select(User).where(User.email == "calisan1@example.com"))
    assert employee.manager.email == "yonetici1@example.com"
    assert verify_password("pw-123", employee.password_hash)
    assert (
        db.scalar(select(PublicHoliday).where(PublicHoliday.date == date(2027, 3, 9))) is not None
    )


@pytest.mark.parametrize("day", range(7))
def test_sample_requests_are_valid_whatever_weekday_the_seed_runs(db: Session, day):
    # Mon 7 Dec 2026 + day: also Saturday/Sunday, where a naive "today..+1" range has 0 workdays.
    today = date(2026, 12, 7 + day)
    seed_users(db, "pw-123")
    seed_holidays(db)
    db.flush()

    created = seed_requests(db, today)
    db.flush()  # would raise on the working_days >= 1 CHECK constraint

    assert created == 8
    assert seed_requests(db, today) == 0
    statuses = set(db.scalars(select(LeaveRequest.status)))
    assert statuses == {
        RequestStatus.PENDING_MANAGER,
        RequestStatus.PENDING_HR,
        RequestStatus.APPROVED,
        RequestStatus.REJECTED,
    }
    users = list(db.scalars(select(User)))
    assert all(b.remaining >= 0 for b in balances_for(db, users, today).values())


def _user(db: Session, **overrides) -> User:
    user = User(
        email="t@example.com",
        full_name="Test",
        password_hash="x",
        role=Role.EMPLOYEE,
        hire_date=date(2020, 1, 1),
    )
    for key, value in overrides.items():
        setattr(user, key, value)
    db.add(user)
    db.flush()
    return user


def test_db_rejects_leave_with_end_before_start(db: Session):
    user = _user(db)
    db.add(
        LeaveRequest(
            user_id=user.id,
            leave_type=LeaveType.ANNUAL,
            start_date=date(2027, 1, 10),
            end_date=date(2027, 1, 5),
            working_days=1,
            status=RequestStatus.PENDING_MANAGER,
        )
    )
    with pytest.raises(IntegrityError, match="leave_dates_ordered"):
        db.flush()


def test_db_rejects_self_manager(db: Session):
    user = _user(db)
    user.manager_id = user.id
    with pytest.raises(IntegrityError, match="no_self_manager"):
        db.flush()
