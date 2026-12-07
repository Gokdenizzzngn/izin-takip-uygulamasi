"""SPEC §5.2: working days = days in [start, end] that are not Sat/Sun and not public holidays."""

from datetime import date

import pytest

from app.domain.working_days import count_working_days, working_days_in_period

NO_HOLIDAYS: frozenset[date] = frozenset()

# December 2026: Mon 7th ... Sun 13th, Mon 14th ...


@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [
        (date(2026, 12, 7), date(2026, 12, 7), 1),  # single Monday
        (date(2026, 12, 7), date(2026, 12, 11), 5),  # Mon-Fri
        (date(2026, 12, 7), date(2026, 12, 13), 5),  # Mon-Sun: weekend excluded
        (date(2026, 12, 12), date(2026, 12, 13), 0),  # Sat-Sun only
        (date(2026, 12, 11), date(2026, 12, 14), 2),  # Fri..Mon across a weekend
        (date(2026, 12, 7), date(2026, 12, 20), 10),  # two full weeks
    ],
)
def test_weekends_are_excluded(start, end, expected):
    assert count_working_days(start, end, NO_HOLIDAYS) == expected


def test_public_holidays_on_weekdays_are_excluded():
    # 29 Oct 2026 (Cumhuriyet Bayramı) is a Thursday.
    holidays = {date(2026, 10, 29)}
    assert count_working_days(date(2026, 10, 26), date(2026, 10, 30), holidays) == 4


def test_holiday_on_a_weekend_is_not_subtracted_twice():
    # 30 May 2026 (Kurban Bayramı 4. gün) is a Saturday.
    holidays = {date(2026, 5, 30)}
    assert count_working_days(date(2026, 5, 25), date(2026, 5, 31), holidays) == 5


def test_range_across_month_and_year_boundaries():
    # Mon 28 Dec 2026 .. Fri 8 Jan 2027, 1 Jan 2027 (Friday) is a holiday.
    holidays = {date(2027, 1, 1)}
    assert count_working_days(date(2026, 12, 28), date(2027, 1, 8), holidays) == 9


def test_holidays_outside_the_range_do_not_matter():
    holidays = {date(2026, 1, 1), date(2027, 1, 1)}
    assert count_working_days(date(2026, 12, 7), date(2026, 12, 11), holidays) == 5


def test_full_bayram_week_counts_only_remaining_workdays():
    # Kurban Bayramı 2026: Wed 27 - Sat 30 May. Week Mon 25 - Sun 31 May.
    holidays = {date(2026, 5, d) for d in (27, 28, 29, 30)}
    assert count_working_days(date(2026, 5, 25), date(2026, 5, 31), holidays) == 2


def test_end_before_start_is_rejected():
    with pytest.raises(ValueError):
        count_working_days(date(2026, 12, 10), date(2026, 12, 9), NO_HOLIDAYS)


# ---- share of a leave inside a period (dashboard "this month", SPEC §7)

DEC = (date(2026, 12, 1), date(2026, 12, 31))


def test_leave_inside_the_period_uses_its_stored_day_count():
    # Stored count wins even if the holiday list changed since the request (SPEC §5.2).
    days = working_days_in_period(date(2026, 12, 7), date(2026, 12, 11), 4, *DEC, holidays=set())
    assert days == 4


@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [
        (date(2026, 12, 28), date(2027, 1, 8), 4),  # runs into next month: Mon–Thu in December
        (date(2026, 11, 26), date(2026, 12, 2), 2),  # started last month: 1–2 Dec
        (date(2026, 11, 30), date(2027, 1, 4), 23),  # covers the whole month
        (date(2026, 12, 31), date(2027, 1, 4), 1),  # only its first day is in December
        (date(2027, 1, 4), date(2027, 1, 8), 0),  # entirely outside
    ],
)
def test_leave_crossing_the_period_counts_only_days_inside(start, end, expected):
    assert working_days_in_period(start, end, 999, *DEC, holidays=set()) == expected


def test_holidays_inside_the_clipped_part_are_excluded():
    holidays = {date(2026, 12, 29)}
    assert working_days_in_period(date(2026, 12, 28), date(2027, 1, 8), 9, *DEC, holidays) == 3
