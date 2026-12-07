"""SQLAlchemy models. See docs/SPEC.md §3 for the data model."""

import enum
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, declared_attr, mapped_column, relationship

from app.db import Base

# Enums live in the pure domain layer; re-exported here for existing imports.
from app.domain.enums import LeaveType, RequestStatus, Role

__all__ = [
    "AdvanceRequest",
    "LeaveBalanceAdjustment",
    "LeaveRequest",
    "LeaveType",
    "PublicHoliday",
    "RequestStatus",
    "Role",
    "User",
]


def _str_enum(enum_cls: type[enum.Enum]) -> Enum:
    # VARCHAR + CHECK constraint instead of a native PG enum: simpler migrations.
    return Enum(
        enum_cls,
        native_enum=False,
        create_constraint=True,
        length=20,
        validate_strings=True,
        values_callable=lambda e: [m.value for m in e],
    )


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class User(TimestampMixin, Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("manager_id IS NULL OR manager_id <> id", name="no_self_manager"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[Role] = mapped_column(_str_enum(Role))
    manager_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    hire_date: Mapped[date] = mapped_column(Date)
    is_active: Mapped[bool] = mapped_column(default=True, server_default="true")

    manager: Mapped["User | None"] = relationship(remote_side=[id], back_populates="reports")
    reports: Mapped[list["User"]] = relationship(back_populates="manager")


class DecisionMixin:
    """Two-step approval fields (SPEC §4): manager step, then HR step."""

    status: Mapped[RequestStatus] = mapped_column(_str_enum(RequestStatus), index=True)
    manager_decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    manager_note: Mapped[str | None] = mapped_column(Text)
    hr_decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    hr_note: Mapped[str | None] = mapped_column(Text)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    @declared_attr
    def user_id(cls) -> Mapped[int]:
        return mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)

    @declared_attr
    def manager_decided_by_id(cls) -> Mapped[int | None]:
        return mapped_column(ForeignKey("users.id", ondelete="SET NULL"))

    @declared_attr
    def hr_decided_by_id(cls) -> Mapped[int | None]:
        return mapped_column(ForeignKey("users.id", ondelete="SET NULL"))

    @declared_attr
    def user(cls) -> Mapped[User]:
        return relationship(foreign_keys=f"{cls.__name__}.user_id")

    @declared_attr
    def manager_decided_by(cls) -> Mapped[User | None]:
        return relationship(foreign_keys=f"{cls.__name__}.manager_decided_by_id")

    @declared_attr
    def hr_decided_by(cls) -> Mapped[User | None]:
        return relationship(foreign_keys=f"{cls.__name__}.hr_decided_by_id")


class LeaveRequest(DecisionMixin, TimestampMixin, Base):
    __tablename__ = "leave_requests"
    __table_args__ = (
        CheckConstraint("end_date >= start_date", name="leave_dates_ordered"),
        CheckConstraint("working_days >= 1", name="leave_positive_days"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    leave_type: Mapped[LeaveType] = mapped_column(_str_enum(LeaveType))
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    working_days: Mapped[int] = mapped_column(Integer)
    reason: Mapped[str | None] = mapped_column(Text)


class AdvanceRequest(DecisionMixin, TimestampMixin, Base):
    __tablename__ = "advance_requests"
    __table_args__ = (CheckConstraint("amount > 0", name="advance_positive_amount"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    currency: Mapped[str] = mapped_column(String(3), default="TRY", server_default="TRY")
    reason: Mapped[str] = mapped_column(Text)


class PublicHoliday(Base):
    __tablename__ = "public_holidays"

    id: Mapped[int] = mapped_column(primary_key=True)
    date: Mapped[date] = mapped_column(Date, unique=True)
    name: Mapped[str] = mapped_column(String(120))


class LeaveBalanceAdjustment(Base):
    __tablename__ = "leave_balance_adjustments"
    __table_args__ = (CheckConstraint("days <> 0", name="adjustment_nonzero"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    days: Mapped[int] = mapped_column(Integer)
    note: Mapped[str] = mapped_column(Text)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    created_by: Mapped[User | None] = relationship(foreign_keys=[created_by_id])
