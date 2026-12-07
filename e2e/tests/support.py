"""Helpers shared by the E2E tests: API setup calls and UI steps."""

from __future__ import annotations

import os
import secrets
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from playwright.sync_api import APIRequestContext, Locator, Page, expect

REPO_ROOT = Path(__file__).resolve().parents[2]
HR_EMAIL = "ik@example.com"


def hr_password() -> str:
    """Seed password of the demo HR user: env var, else the .env, else .env.example."""
    if value := os.environ.get("SEED_PASSWORD"):
        return value
    for name in (".env", ".env.example"):
        path = REPO_ROOT / name
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.startswith("SEED_PASSWORD="):
                    return line.split("=", 1)[1].strip()
    raise RuntimeError("SEED_PASSWORD not found (set the env var)")


@dataclass(frozen=True)
class Person:
    id: int
    email: str
    full_name: str
    password: str


class Api:
    """Thin JSON client for test setup. Uses the same origin as the UI (nginx proxies /api)."""

    def __init__(self, request: APIRequestContext):
        self.request = request

    def token(self, email: str, password: str) -> str:
        res = self.request.post("/api/auth/login", data={"email": email, "password": password})
        assert res.ok, res.text()
        return res.json()["access_token"]

    def call(self, method: str, path: str, token: str, body: dict | None = None, status=200):
        res = self.request.fetch(
            path,
            method=method,
            headers={"Authorization": f"Bearer {token}"},
            data=body,
        )
        assert res.status == status, f"{method} {path} → {res.status}: {res.text()}"
        return res.json() if res.text() else None


def create_person(api: Api, hr_token: str, role: str, label: str, manager_id: int | None) -> Person:
    """A fresh user with a unique email, so tests never depend on demo data or on earlier runs."""
    tag = secrets.token_hex(4)
    password = secrets.token_urlsafe(16)
    body = {
        "email": f"e2e-{label}-{tag}@example.com",
        "full_name": f"E2E {label.capitalize()} {tag}",
        "password": password,
        "role": role,
        "manager_id": manager_id,
        "hire_date": "2020-01-06",
    }
    user = api.call("POST", "/api/users", hr_token, body, status=201)
    return Person(user["id"], body["email"], body["full_name"], password)


def future_week(weeks_ahead: int = 3) -> tuple[date, date]:
    """Monday–Friday a few weeks ahead (always in the future, regardless of today's date)."""
    today = date.today()
    monday = today + timedelta(days=7 * weeks_ahead - today.weekday())
    return monday, monday + timedelta(days=4)


# ---- UI steps ---------------------------------------------------------------------------------


def login(page: Page, email: str, password: str) -> None:
    page.goto("/login")
    page.get_by_label("E-posta").fill(email)
    page.get_by_label("Parola").fill(password)
    page.get_by_role("button", name="Giriş yap").click()
    expect(page.get_by_role("heading", name="Hoş geldiniz")).to_be_visible()


def logout(page: Page) -> None:
    page.get_by_role("button", name="Çıkış").click()
    expect(page.get_by_role("button", name="Giriş yap")).to_be_visible()


def balance_value(page: Page, label: str) -> Locator:
    """The <dd> of one figure in the balance card, e.g. 'Kullanılabilir' → '34 gün'."""
    card = page.get_by_role("region", name="İzin bakiyesi")
    return card.locator("div").filter(has=page.get_by_text(label, exact=True)).locator("dd")


def request_row(page: Page, kind: str, owner_or_text: str) -> Locator:
    return page.locator(f"[data-testid^=request-{kind}-]").filter(has_text=owner_or_text)


def go(page: Page, menu_item: str) -> None:
    """Click an item of the top navigation bar (exact: page links reuse the words)."""
    page.get_by_role("navigation").get_by_role("link", name=menu_item, exact=True).click()
