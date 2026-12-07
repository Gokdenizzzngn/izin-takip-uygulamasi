from collections.abc import Collection
from datetime import date, timedelta

SATURDAY = 5


def count_working_days(start: date, end: date, holidays: Collection[date]) -> int:
    """Days in [start, end] (inclusive) that are not weekends or public holidays (SPEC §5.2)."""
    if end < start:
        raise ValueError("end must not be before start")
    total = 0
    day = start
    while day <= end:
        if day.weekday() < SATURDAY and day not in holidays:
            total += 1
        day += timedelta(days=1)
    return total


def working_days_in_period(
    start: date,
    end: date,
    stored_days: int,
    period_start: date,
    period_end: date,
    holidays: Collection[date],
) -> int:
    """Working days of the leave [start, end] that fall inside [period_start, period_end].

    A leave entirely inside the period keeps its stored count (fixed at creation, SPEC §5.2);
    only the clipped part of a leave crossing the period boundary is counted afresh.
    """
    lo, hi = max(start, period_start), min(end, period_end)
    if lo > hi:
        return 0
    if (lo, hi) == (start, end):
        return stored_days
    return count_working_days(lo, hi, holidays)
