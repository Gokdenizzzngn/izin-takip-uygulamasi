"""SPEC §5.3: cumulative seniority-based entitlement (Labor Law art. 53).

Each completed service year k earns: 14 days for k in 1..5, 20 for k in 6..14, 26 for k >= 15.
"""

from datetime import date

import pytest

from app.domain.entitlement import annual_rate, completed_service_years, earned_days

HIRE = date(2010, 6, 15)


@pytest.mark.parametrize(
    ("as_of", "expected"),
    [
        (date(2010, 6, 15), 0),  # first day
        (date(2011, 6, 14), 0),  # one day before first anniversary
        (date(2011, 6, 15), 1),  # first anniversary
        (date(2015, 6, 15), 5),
        (date(2025, 6, 14), 14),
        (date(2025, 6, 15), 15),
    ],
)
def test_completed_service_years_change_on_the_anniversary(as_of, expected):
    assert completed_service_years(HIRE, as_of) == expected


def test_no_service_years_before_hire_date():
    assert completed_service_years(HIRE, date(2009, 1, 1)) == 0


def test_feb_29_hire_anniversary_is_feb_28_in_common_years():
    hire = date(2024, 2, 29)
    assert completed_service_years(hire, date(2025, 2, 27)) == 0
    assert completed_service_years(hire, date(2025, 2, 28)) == 1
    assert completed_service_years(hire, date(2028, 2, 28)) == 3  # leap year: anniversary is 29th
    assert completed_service_years(hire, date(2028, 2, 29)) == 4


@pytest.mark.parametrize(
    ("service_year", "rate"),
    [(1, 14), (5, 14), (6, 20), (14, 20), (15, 26), (30, 26)],
)
def test_annual_rate_by_service_year(service_year, rate):
    assert annual_rate(service_year) == rate


def test_annual_rate_rejects_non_positive_years():
    with pytest.raises(ValueError):
        annual_rate(0)


@pytest.mark.parametrize(
    ("years", "expected"),
    [
        (0, 0),
        (1, 14),
        (5, 70),
        (6, 90),  # 70 + 20
        (14, 250),  # 70 + 9 * 20
        (15, 276),  # 70 + 9 * 20 + 26  (worked example in SPEC §5.3)
        (16, 302),
    ],
)
def test_earned_days_is_cumulative(years, expected):
    as_of = date(HIRE.year + years, HIRE.month, HIRE.day)
    assert earned_days(HIRE, as_of) == expected


def test_earned_days_does_not_grow_before_the_anniversary():
    assert earned_days(HIRE, date(2011, 6, 14)) == 0
    assert earned_days(HIRE, date(2016, 6, 14)) == 70  # 5 completed years, 6th not yet
