"""SPEC §10 E2E (1): annual leave → manager pre-approval → HR final approval → balance drops."""

from playwright.sync_api import Page, expect

from .support import (
    HR_EMAIL,
    balance_value,
    future_week,
    go,
    hr_password,
    login,
    logout,
    request_row,
)


def test_two_step_approval_reduces_the_balance(page: Page, api, team):
    start, end = future_week()
    employee_token = api.token(team.employee.email, team.employee.password)
    before = api.call("GET", "/api/me/balance", employee_token)
    days = api.call(
        "GET",
        f"/api/leave-requests/preview?start_date={start}&end_date={end}",
        employee_token,
    )["working_days"]
    assert days > 0

    # Employee: the dashboard shows the API's figures, then a leave request is made in the form.
    login(page, team.employee.email, team.employee.password)
    expect(balance_value(page, "Kullanılabilir")).to_have_text(f"{before['available']} gün")
    go(page, "Taleplerim")
    page.get_by_label("Başlangıç").fill(start.isoformat())
    page.get_by_label("Bitiş").fill(end.isoformat())
    expect(page.get_by_test_id("working-days")).to_contain_text(f"{days} iş günü")
    page.get_by_role("button", name="Talep oluştur").click()
    expect(page.get_by_text("İzin talebiniz oluşturuldu.")).to_be_visible()
    expect(request_row(page, "leave", "Yıllık izin")).to_contain_text("Yönetici onayı bekliyor")
    go(page, "Panom")
    # Pending days are reserved immediately: available drops, used does not.
    expect(balance_value(page, "Onay bekleyen")).to_have_text(f"{before['pending'] + days} gün")
    expect(balance_value(page, "Kullanılabilir")).to_have_text(f"{before['available'] - days} gün")
    expect(balance_value(page, "Kullanılan")).to_have_text(f"{before['used']} gün")
    logout(page)

    # Manager: pre-approval moves it to HR (and out of the manager's queue).
    login(page, team.manager.email, team.manager.password)
    go(page, "Yönetici Paneli")
    expect(page.get_by_test_id("actionable-count")).to_have_text("1")
    row = request_row(page, "leave", team.employee.full_name)
    row.get_by_role("button", name="Onayla").click()
    expect(row).to_have_count(0)
    expect(page.get_by_text("Bekleyen talep yok.")).to_be_visible()
    logout(page)

    # HR: final approval.
    login(page, HR_EMAIL, hr_password())
    go(page, "Yönetici Paneli")
    row = request_row(page, "leave", team.employee.full_name)
    expect(row).to_contain_text("İK onayı bekliyor")
    expect(row).to_contain_text(f"Yönetici: {team.manager.full_name}")
    row.get_by_role("button", name="Onayla").click()
    expect(row).to_have_count(0)
    logout(page)

    # Employee: approved, days moved from pending to used.
    login(page, team.employee.email, team.employee.password)
    expect(balance_value(page, "Kullanılan")).to_have_text(f"{before['used'] + days} gün")
    expect(balance_value(page, "Onay bekleyen")).to_have_text(f"{before['pending']} gün")
    expect(balance_value(page, "Kullanılabilir")).to_have_text(f"{before['available'] - days} gün")
    expect(balance_value(page, "Kalan")).to_have_text(f"{before['remaining'] - days} gün")
    go(page, "Taleplerim")
    expect(request_row(page, "leave", "Yıllık izin")).to_contain_text("Onaylandı")
