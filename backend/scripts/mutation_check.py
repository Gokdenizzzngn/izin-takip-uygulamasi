"""Mutation check for the domain layer: run with `uv run python scripts/mutation_check.py`.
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
]

survivors = []
for path, old, new, label in MUTANTS:
    p = Path(path)
    # Bytes, not text: text mode on Windows would rewrite LF as CRLF on restore.
    original = p.read_bytes()
    assert original.count(old.encode()) == 1, f"pattern not unique/found in {path}: {old}"
    p.write_bytes(original.replace(old.encode(), new.encode()))
    try:
        r = subprocess.run(
            [sys.executable, "-m", "pytest", "tests/domain", "-q", "-x", "-p", "no:cacheprovider"],
            capture_output=True,
            text=True,
        )
    finally:
        p.write_bytes(original)
    killed = r.returncode != 0
    print(f"{'KILLED  ' if killed else 'SURVIVED'}  {label}")
    if not killed:
        survivors.append(label)
print(f"\n{len(MUTANTS) - len(survivors)}/{len(MUTANTS)} mutants killed")
