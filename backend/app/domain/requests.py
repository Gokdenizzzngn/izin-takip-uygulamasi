"""Validation of new leave and advance requests (SPEC §5.5, §6)."""

from datetime import date
from decimal import Decimal

from app.domain.enums import LeaveType
from app.domain.errors import InvalidState, RuleViolation

MAX_ADVANCE_AMOUNT = Decimal("100000.00")
MAX_LEAVE_RANGE_DAYS = 366
REASON_REQUIRED_TYPES = frozenset({LeaveType.EXCUSE, LeaveType.UNPAID})


def _blank(text: str | None) -> bool:
    return not (text and text.strip())


def ranges_overlap(a_start: date, a_end: date, b_start: date, b_end: date) -> bool:
    """Inclusive date ranges overlap."""
    return a_start <= b_end and b_start <= a_end


def validate_date_range(start_date: date, end_date: date) -> None:
    """Check before counting working days: the range must be ordered and at most 366 days."""
    if end_date < start_date:
        raise RuleViolation("invalid_date_range", "Bitiş tarihi başlangıçtan önce olamaz.")
    if (end_date - start_date).days + 1 > MAX_LEAVE_RANGE_DAYS:
        raise RuleViolation(
            "range_too_long", "Bir izin talebi en fazla 1 yıllık aralık kapsayabilir."
        )


def validate_new_leave(
    *,
    leave_type: LeaveType,
    start_date: date,
    end_date: date,
    working_days: int,
    reason: str | None,
    today: date,
    available_days: int,
    has_overlap: bool,
) -> None:
    validate_date_range(start_date, end_date)
    if start_date < today:
        raise RuleViolation("start_in_past", "Geçmiş tarihli izin talebi oluşturulamaz.")
    if working_days < 1:
        raise RuleViolation("no_working_days", "Seçilen aralıkta iş günü bulunmuyor.")
    if leave_type in REASON_REQUIRED_TYPES and _blank(reason):
        raise RuleViolation("reason_required", "Bu izin türü için açıklama zorunludur.")
    if has_overlap:
        raise InvalidState(
            "overlapping_request", "Bu tarihlerle çakışan başka bir izin talebiniz var."
        )
    if leave_type == LeaveType.ANNUAL and working_days > available_days:
        raise RuleViolation(
            "insufficient_balance",
            f"Yetersiz izin bakiyesi: {working_days} gün istendi, "
            f"{available_days} gün kullanılabilir.",
        )


def ensure_balance_for_approval(*, working_days: int, remaining: int) -> None:
    """At final approval the remaining balance must not go negative (SPEC §5.5/6)."""
    if working_days > remaining:
        raise RuleViolation(
            "insufficient_balance",
            f"Yetersiz izin bakiyesi: {working_days} gün gerekli, {remaining} gün kalan.",
        )


def validate_new_advance(amount: Decimal, reason: str | None, *, has_pending: bool) -> None:
    if amount <= 0 or amount > MAX_ADVANCE_AMOUNT or amount != amount.quantize(Decimal("0.01")):
        raise RuleViolation(
            "invalid_amount",
            "Avans tutarı 0'dan büyük, en fazla 100.000,00 TL ve "
            "en fazla 2 ondalık basamaklı olmalıdır.",
        )
    if _blank(reason):
        raise RuleViolation("reason_required", "Avans talebi için açıklama zorunludur.")
    if has_pending:
        raise InvalidState("pending_advance_exists", "Sonuçlanmamış bir avans talebiniz zaten var.")
