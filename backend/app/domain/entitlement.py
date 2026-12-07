"""Seniority-based annual leave entitlement (SPEC §5.3, Labor Law art. 53)."""

import calendar
from datetime import date


def _anniversary(hire_date: date, year: int) -> date:
    # Feb 29 hires have their anniversary on Feb 28 in common years.
    if hire_date.month == 2 and hire_date.day == 29 and not calendar.isleap(year):
        return date(year, 2, 28)
    return hire_date.replace(year=year)


def completed_service_years(hire_date: date, as_of: date) -> int:
    if as_of < hire_date:
        return 0
    years = as_of.year - hire_date.year
    if as_of < _anniversary(hire_date, as_of.year):
        years -= 1
    return years


def annual_rate(service_year: int) -> int:
    """Days earned when the given (1-based) service year is completed."""
    if service_year < 1:
        raise ValueError("service_year starts at 1")
    if service_year <= 5:
        return 14
    if service_year < 15:
        return 20
    return 26


def earned_days(hire_date: date, as_of: date) -> int:
    """Total days earned since hiring; unused days carry over (cumulative model)."""
    years = completed_service_years(hire_date, as_of)
    return sum(annual_rate(k) for k in range(1, years + 1))
