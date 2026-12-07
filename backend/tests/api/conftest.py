from dataclasses import dataclass
from datetime import date

import pytest
from sqlalchemy.orm import Session

from app.clock import get_today
from app.main import app
from app.models import Role, User
from tests.factories import make_user

TODAY = date(2026, 12, 7)  # a Monday


@pytest.fixture(autouse=True)
def pinned_today():
    app.dependency_overrides[get_today] = lambda: TODAY
    yield
    app.dependency_overrides.pop(get_today, None)


@dataclass
class Org:
    hr: User
    hr2: User
    manager: User  # no manager of their own -> their requests start at the HR step
    other_manager: User
    employee: User  # reports to manager, hired 2020-01-10 -> 6 years -> 90 days earned
    peer: User  # also reports to manager
    outsider: User  # reports to other_manager
    newcomer: User  # reports to manager, hired < 1 year ago -> 0 days earned


@pytest.fixture
def org(db: Session) -> Org:
    hr = make_user(db, role=Role.HR, full_name="İK Bir")
    hr2 = make_user(db, role=Role.HR, full_name="İK İki")
    manager = make_user(db, role=Role.MANAGER, full_name="Yönetici A")
    other_manager = make_user(db, role=Role.MANAGER, full_name="Yönetici B")
    return Org(
        hr=hr,
        hr2=hr2,
        manager=manager,
        other_manager=other_manager,
        employee=make_user(db, manager=manager, hire_date=date(2020, 1, 10), full_name="Çalışan"),
        peer=make_user(db, manager=manager, full_name="Ekip Arkadaşı"),
        outsider=make_user(db, manager=other_manager, full_name="Başka Ekip"),
        newcomer=make_user(db, manager=manager, hire_date=date(2026, 5, 4), full_name="Yeni"),
    )
