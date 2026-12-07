"""SPEC §10 E2E (2): advance request → manager rejects with a reason → employee sees the reason."""

from playwright.sync_api import Page, expect

from .support import go, login, logout, request_row


def test_rejected_advance_shows_the_reason_to_the_employee(page: Page, team):
    reason = "Bu çeyrekte avans bütçesi doldu"

    login(page, team.employee.email, team.employee.password)
    go(page, "Taleplerim")
    page.get_by_role("tab", name="Avans").click()
    page.get_by_label("Tutar (TL)").fill("2.500,50")
    page.get_by_label("Açıklama (zorunlu)").fill("Kira depozitosu")
    page.get_by_role("button", name="Talep oluştur").click()
    expect(page.get_by_text("Avans talebiniz oluşturuldu.")).to_be_visible()
    row = request_row(page, "advance", "Kira depozitosu")
    expect(row).to_contain_text("₺2.500,50")
    expect(row).to_contain_text("Yönetici onayı bekliyor")
    logout(page)

    login(page, team.manager.email, team.manager.password)
    go(page, "Yönetici Paneli")
    row = request_row(page, "advance", team.employee.full_name)
    row.get_by_role("button", name="Reddet…").click()
    reject = row.get_by_role("button", name="Reddet", exact=True)
    expect(reject).to_be_disabled()  # a reason is mandatory
    row.get_by_label("Red gerekçesi").fill(reason)
    reject.click()
    expect(row).to_have_count(0)
    logout(page)

    login(page, team.employee.email, team.employee.password)
    go(page, "Taleplerim")
    page.get_by_role("tab", name="Avans").click()
    row = request_row(page, "advance", "Kira depozitosu")
    expect(row).to_contain_text("Reddedildi")
    expect(row).to_contain_text(f"Yönetici: {team.manager.full_name} — “{reason}”")
    expect(row.get_by_role("button")).to_have_count(0)  # nothing left to do on a closed request
