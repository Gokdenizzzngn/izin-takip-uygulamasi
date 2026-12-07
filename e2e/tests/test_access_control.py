"""SPEC §10 E2E (3): unauthorized pages are blocked, in the UI and (above all) by the API."""

import pytest
from playwright.sync_api import Page, expect

from .support import login


def test_anonymous_user_is_sent_to_login(page: Page):
    page.goto("/yonetim")
    expect(page).to_have_url("/login")
    expect(page.get_by_role("button", name="Giriş yap")).to_be_visible()


def test_employee_cannot_open_manager_or_hr_pages(page: Page, team):
    login(page, team.employee.email, team.employee.password)
    expect(page.get_by_role("link", name="Yönetici Paneli")).to_have_count(0)
    expect(page.get_by_role("link", name="İK İşlemleri")).to_have_count(0)

    for path in ("/yonetim", "/ik"):
        page.goto(path)
        expect(page.get_by_role("heading", name="Erişim engellendi")).to_be_visible()


def test_manager_cannot_open_hr_page(page: Page, team):
    login(page, team.manager.email, team.manager.password)
    page.goto("/ik")
    expect(page.get_by_role("heading", name="Erişim engellendi")).to_be_visible()
    page.goto("/yonetim")
    expect(page.get_by_role("heading", name="Yönetici Paneli")).to_be_visible()


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/users"),
        ("POST", "/api/holidays"),
        ("GET", "/api/team"),
        ("GET", "/api/leave-requests?scope=all"),
    ],
)
def test_api_refuses_employee_even_without_the_ui(api, team, method, path):
    """Hiding a menu is not security: the same calls made directly must get 403."""
    token = api.token(team.employee.email, team.employee.password)
    body = {"date": "2030-01-02", "name": "x"} if method == "POST" else None
    api.call(method, path, token, body, status=403)
