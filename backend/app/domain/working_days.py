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
