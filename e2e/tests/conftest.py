from collections.abc import Iterator
from dataclasses import dataclass

import pytest
from playwright.sync_api import Playwright

from .support import HR_EMAIL, Api, Person, create_person, hr_password


@pytest.fixture(scope="session")
def api(playwright: Playwright, base_url: str) -> Iterator[Api]:
    request = playwright.request.new_context(base_url=base_url)
    health = request.get("/api/health")
    assert health.ok, f"Stack not reachable at {base_url} — run `docker compose up -d` first"
    yield Api(request)
    request.dispose()


@pytest.fixture(scope="session")
def hr_token(api: Api) -> str:
    return api.token(HR_EMAIL, hr_password())


@dataclass(frozen=True)
class Team:
    manager: Person
    employee: Person


@pytest.fixture
def team(api: Api, hr_token: str) -> Iterator[Team]:
    """A new manager with one new employee. Deactivated afterwards (reports first)."""
    manager = create_person(api, hr_token, "MANAGER", "yonetici", None)
    employee = create_person(api, hr_token, "EMPLOYEE", "calisan", manager.id)
    yield Team(manager, employee)
    for person in (employee, manager):
        api.call("PATCH", f"/api/users/{person.id}", hr_token, {"is_active": False})
