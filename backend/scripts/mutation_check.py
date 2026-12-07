"""Mutation check: `uv run python scripts/mutation_check.py [domain] [api]` (api needs the DB).
A surviving mutant means the tests did not notice the bug."""

import subprocess
import sys
from pathlib import Path

MUTANTS = [
    ("app/domain/working_days.py", "while day <= end:", "while day < end:", "end date excluded"),
    ("app/domain/working_days.py", "day not in holidays", "True", "holidays ignored"),
    (
        "app/domain/entitlement.py",
        "if service_year <= 5:",
        "if service_year < 5:",
        "5th year gets 20",
    ),
    (
        "app/domain/entitlement.py",
        "if service_year < 15:",
        "if service_year <= 15:",
        "15th year gets 20",
    ),
    (
        "app/domain/entitlement.py",
        "if as_of < _anniversary(hire_date, as_of.year):",
        "if as_of <= _anniversary(hire_date, as_of.year):",
        "anniversary day not counted",
    ),
    ("app/domain/entitlement.py", "not calendar.isleap(year)", "False", "feb 29 rule removed"),
    (
        "app/domain/balance.py",
        "return self.remaining - self.pending",
        "return self.remaining",
        "pending ignored",
    ),
    (
        "app/domain/balance.py",
        "self.earned + self.adjustment - self.used",
        "self.earned - self.used",
        "adjustment ignored",
    ),
    ("app/domain/workflow.py", "if actor.id == owner.id:", "if False:", "self-decision allowed"),
    ("app/domain/workflow.py", "if step not in allowed:", "if False:", "step check removed"),
    (
        "app/domain/workflow.py",
        "return Decision(RequestStatus.PENDING_HR, step)",
        "return Decision(RequestStatus.APPROVED, step)",
        "manager approval final",
    ),
    (
        "app/domain/workflow.py",
        "if not approve and not (note and note.strip()):",
        "if not approve and not note:",
        "whitespace note accepted",
    ),
    (
        "app/domain/workflow.py",
        "if today < start_date:",
        "if today <= start_date:",
        "cancel on start day",
    ),
    (
        "app/domain/workflow.py",
        "if status == RequestStatus.APPROVED and kind == RequestKind.LEAVE:",
        "if status == RequestStatus.APPROVED:",
        "approved advance cancellable",
    ),
    ("app/domain/workflow.py", "if actor_id != owner.id:", "if False:", "anyone can cancel"),
    (
        "app/domain/requests.py",
        "if start_date < today:",
        "if start_date <= today:",
        "today rejected",
    ),
    (
        "app/domain/requests.py",
        "working_days > available_days",
        "working_days >= available_days",
        "exact balance rejected",
    ),
    (
        "app/domain/requests.py",
        "if leave_type == LeaveType.ANNUAL and working_days",
        "if working_days",
        "balance checked for all types",
    ),
    (
        "app/domain/requests.py",
        "return a_start <= b_end and b_start <= a_end",
        "return a_start < b_end and b_start < a_end",
        "overlap exclusive",
    ),
    (
        "app/domain/requests.py",
        "amount > MAX_ADVANCE_AMOUNT",
        "amount >= MAX_ADVANCE_AMOUNT",
        "max amount rejected",
    ),
    (
        "app/domain/requests.py",
        ' or amount != amount.quantize(Decimal("0.01"))',
        "",
        "3 decimals accepted",
    ),
    ("app/domain/requests.py", "if has_pending:", "if False:", "multiple pending advances"),
    (
        "app/domain/requests.py",
        "(end_date - start_date).days + 1 > MAX_LEAVE_RANGE_DAYS",
        "(end_date - start_date).days > MAX_LEAVE_RANGE_DAYS",
        "range limit off by one",
    ),
    (
        "app/domain/working_days.py",
        "    lo, hi = max(start, period_start), min(end, period_end)",
        "    lo, hi = start, end",
        "period clipping removed",
    ),
    (
        "app/domain/working_days.py",
        "    if lo > hi:",
        "    if lo >= hi:",
        "one-day overlap ignored",
    ),
    (
        "app/domain/working_days.py",
        "    if (lo, hi) == (start, end):",
        "    if lo == start:",
        "stored count used for leave crossing period end",
    ),
]

# Service / API layer mutants, checked against the API integration tests (need the test DB).
SERVICE_MUTANTS = [
    (
        "app/services/requests.py",
        " or req.user.manager_id == user.id:",
        ":",
        "manager cannot view report's request",
    ),
    (
        "app/services/requests.py",
        "    if user.id == req.user_id or user.role == Role.HR",
        "    if True or user.id == req.user_id or user.role == Role.HR",
        "anyone can view any request",
    ),
    (
        "app/services/requests.py",
        "ensure_balance_for_approval(working_days=req.working_days, remaining=balance.remaining)",
        "None",
        "no balance recheck at final approval",
    ),
    (
        "app/services/requests.py",
        "LeaveRequest.end_date >= start_date,",
        "LeaveRequest.end_date > start_date,",
        "overlap misses shared boundary day",
    ),
    (
        "app/services/requests.py",
        "available_days=balance.available,",
        "available_days=balance.remaining,",
        "pending days not reserved",
    ),
    (
        "app/services/requests.py",
        "        cond = User.manager_id == user.id",
        "        cond = true()",
        "team scope leaks other teams",
    ),
    (
        "app/services/requests.py",
        "cond = and_(or_(manager_step, hr_step), model.user_id != user.id)",
        "cond = or_(manager_step, hr_step)",
        "own request listed as actionable",
    ),
    (
        "app/services/balances.py",
        "target = used if status == RequestStatus.APPROVED else pending",
        "target = pending if status == RequestStatus.APPROVED else used",
        "used and pending swapped",
    ),
    (
        "app/services/balances.py",
        "LeaveRequest.leave_type == LeaveType.ANNUAL,",
        "LeaveRequest.leave_type.isnot(None),",
        "non-annual leave counted in balance",
    ),
    (
        "app/services/users.py",
        "            _move_manager_step_to_hr(db, user.id)",
        "            pass",
        "requests stuck after manager removal",
    ),
    (
        "app/services/users.py",
        "        if current.id == user_id:",
        "        if False:",
        "manager cycle allowed",
    ),
    (
        "app/services/users.py",
        "    if deactivating or demoting:",
        "    if deactivating:",
        "manager with team can be demoted",
    ),
    (
        "app/services/users.py",
        "    if manager.role not in (Role.MANAGER, Role.HR):",
        "    if False:",
        "employee can be a manager",
    ),
    (
        "app/routers/team.py",
        "    if user.role != Role.HR:",
        "    if True:",
        "HR team limited to direct reports",
    ),
    (
        "app/routers/admin.py",
        " or user.manager_id == viewer.id",
        "",
        "manager cannot see report's balance",
    ),
    (
        "app/routers/team.py",
        "            LeaveRequest.start_date <= end,",
        "            LeaveRequest.start_date < end,",
        "on-leave-today misses leave starting today",
    ),
    (
        "app/services/users.py",
        "User.is_active.is_(True), User.id != user.id",
        "User.id != user.id",
        "inactive HR counted as remaining HR",
    ),
    (
        "app/services/users.py",
        '        and (deactivating or ("role" in fields and body.role not in (None, Role.HR)))',
        "        and deactivating",
        "last HR can demote themself",
    ),
    (
        "app/services/users.py",
        "        reactivating and user.manager_id is not None",
        "        False and user.manager_id is not None",
        "reactivation keeps an invalid manager",
    ),
    (
        "app/routers/admin.py",
        "Query(None, ge=1, le=9999)",
        "None",
        "holiday year unbounded (500)",
    ),
    (
        "app/routers/team.py",
        "            month_start,\n            month_end,",
        "            leave.start_date,\n            leave.end_date,",
        "monthly days not clipped to the month",
    ),
]


def run(mutants, test_path):
    survivors = []
    for path, old, new, label in mutants:
        p = Path(path)
        # Bytes, not text: text mode on Windows would rewrite LF as CRLF on restore.
        original = p.read_bytes()
        assert original.count(old.encode()) == 1, f"pattern not unique/found in {path}: {old}"
        p.write_bytes(original.replace(old.encode(), new.encode()))
        try:
            r = subprocess.run(
                [sys.executable, "-m", "pytest", test_path, "-q", "-x", "-p", "no:cacheprovider"],
                capture_output=True,
                text=True,
            )
        finally:
            p.write_bytes(original)
        killed = r.returncode != 0
        print(f"{'KILLED  ' if killed else 'SURVIVED'}  {label}")
        if not killed:
            survivors.append(label)
    print(
        f"{len(mutants) - len(survivors)}/{len(mutants)} mutants killed ({test_path})", end="\n\n"
    )
    return survivors


if __name__ == "__main__":
    groups = sys.argv[1:] or ["domain", "api"]
    survived = []
    if "domain" in groups:
        survived += run(MUTANTS, "tests/domain")
    if "api" in groups:
        survived += run(SERVICE_MUTANTS, "tests/api")
    sys.exit(1 if survived else 0)
