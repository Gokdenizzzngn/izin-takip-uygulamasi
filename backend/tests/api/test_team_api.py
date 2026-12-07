"""Team overview and manager/HR dashboard (SPEC §7)."""

from datetime import date

import pytest

from tests.api.conftest import TODAY, Org
from tests.api.helpers import LEAVE, act, error_code, get, ok, post_advance, post_leave


def approve_both(client, org: Org, req_id: int, base: str = LEAVE) -> None:
    ok(act(client, org.manager, base, req_id, "approve"))
    ok(act(client, org.hr, base, req_id, "approve"))


def test_manager_sees_only_direct_reports_with_balances(client, org: Org):
    team = ok(get(client, org.manager, "/api/team"))

    names = {m["user"]["full_name"] for m in team}
    assert names == {"Çalışan", "Ekip Arkadaşı", "Yeni"}
    employee = next(m for m in team if m["user"]["id"] == org.employee.id)
    assert employee["balance"]["earned"] == 90
    assert employee["balance"]["service_years"] == 6


def test_hr_sees_every_active_user(client, org: Org):
    team = ok(get(client, org.hr, "/api/team"))
    assert len(team) == 8


def test_employee_cannot_see_team(client, org: Org):
    assert error_code(get(client, org.employee, "/api/team"), 403) == "forbidden"
    assert error_code(get(client, org.employee, "/api/dashboard/summary"), 403) == "forbidden"


def test_dashboard_summary_for_manager(client, org: Org):
    # Approved leave covering today (Mon) and this week.
    today_leave = ok(post_leave(client, org.employee, TODAY, date(2026, 12, 8)), 201)
    approve_both(client, org, today_leave["id"])
    # Pending items waiting for the manager.
    ok(post_leave(client, org.peer, date(2026, 12, 21), date(2026, 12, 22)), 201)
    ok(post_advance(client, org.peer, "1000.25"), 201)
    ok(post_advance(client, org.employee, "500"), 201)
    # Another team's activity must not leak in.
    ok(post_advance(client, org.outsider, "9999"), 201)

    s = ok(get(client, org.manager, "/api/dashboard/summary"))

    assert s["actionable_count"] == 3  # 1 leave + 2 advances at the manager step
    assert s["pending_leave_count"] == 1
    assert s["pending_advance_count"] == 2
    assert s["pending_advance_total"] == "1500.25"
    assert s["approved_leave_days_this_month"] == 2
    assert [x["user"]["id"] for x in s["on_leave_today"]] == [org.employee.id]
    assert [x["user"]["id"] for x in s["on_leave_this_week"]] == [org.employee.id]


def test_dashboard_week_excludes_leave_outside_this_week(client, org: Org):
    later = ok(post_leave(client, org.employee, date(2026, 12, 15), date(2026, 12, 16)), 201)
    approve_both(client, org, later["id"])

    s = ok(get(client, org.manager, "/api/dashboard/summary"))

    assert s["on_leave_today"] == []
    assert s["on_leave_this_week"] == []
    assert s["approved_leave_days_this_month"] == 2


@pytest.mark.parametrize(("who", "expected"), [("manager", 1), ("hr", 1)])
def test_actionable_count_differs_by_role(client, org: Org, who, expected):
    ok(post_leave(client, org.employee, date(2026, 12, 21), date(2026, 12, 22)), 201)  # manager
    ok(post_leave(client, org.other_manager, date(2026, 12, 21), date(2026, 12, 22)), 201)  # hr

    s = ok(get(client, getattr(org, who), "/api/dashboard/summary"))

    assert s["actionable_count"] == expected


def test_monthly_approved_days_count_only_days_inside_the_month(client, org: Org):
    """SPEC §7 'bu ay onaylanan izin günü': working days of approved leave that fall in this month.
    A leave crossing the month boundary is split between the months it covers."""
    from app.clock import get_today
    from app.main import app

    # 28–31 Dec (Mon–Thu) = 4 days in December, 1 Jan (Fri) + 4–8 Jan = 6 days in January.
    crossing = ok(post_leave(client, org.employee, date(2026, 12, 28), date(2027, 1, 8)), 201)
    assert crossing["working_days"] == 10
    approve_both(client, org, crossing["id"])
    # Unpaid leave counts too: these are days of leave, not balance usage.
    unpaid = ok(
        post_leave(client, org.peer, date(2026, 12, 9), date(2026, 12, 9), "UNPAID", "Taşınma"),
        201,
    )
    approve_both(client, org, unpaid["id"])
    # Pending leave in December does not count.
    ok(post_leave(client, org.newcomer, date(2026, 12, 10), date(2026, 12, 10), "EXCUSE", "X"), 201)

    december = ok(get(client, org.manager, "/api/dashboard/summary"))
    assert december["approved_leave_days_this_month"] == 4 + 1

    app.dependency_overrides[get_today] = lambda: date(2027, 1, 5)  # restored by the fixture
    january = ok(get(client, org.manager, "/api/dashboard/summary"))
    assert january["approved_leave_days_this_month"] == 6


def test_manager_sees_only_direct_reports_not_the_level_below(client, db, org: Org):
    """SPEC §2 [V]: a manager's scope is direct reports only (no deeper levels)."""
    from app.domain.enums import Role
    from tests.factories import make_user

    team_lead = make_user(db, role=Role.MANAGER, manager=org.manager, full_name="Takım Lideri")
    deep = make_user(db, manager=team_lead, full_name="Alt Kademe")
    req = ok(post_leave(client, deep, date(2026, 12, 14), date(2026, 12, 15)), 201)

    team_ids = {m["user"]["id"] for m in ok(get(client, org.manager, "/api/team"))}
    assert team_lead.id in team_ids and deep.id not in team_ids
    assert get(client, org.manager, f"{LEAVE}/{req['id']}").status_code == 403
    team_requests = ok(get(client, org.manager, LEAVE, scope="team"))
    assert req["id"] not in {r["id"] for r in team_requests}
    # ...while their own manager (the team lead) does see and decide it.
    assert ok(get(client, team_lead, f"{LEAVE}/{req['id']}"))["actions"]["can_decide"] is True
