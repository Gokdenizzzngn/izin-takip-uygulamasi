from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

from app.domain.enums import LeaveType, RequestStatus, Role

ShortText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)]


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------- users / auth


class UserBrief(ORM):
    id: int
    full_name: str
    email: str


class UserOut(ORM):
    id: int
    email: str
    full_name: str
    role: Role
    manager_id: int | None
    hire_date: date
    is_active: bool


class UserAdminOut(UserOut):
    manager: UserBrief | None


class UserCreate(BaseModel):
    email: EmailStr
    full_name: Name
    password: Annotated[str, StringConstraints(min_length=8, max_length=128)]
    role: Role
    manager_id: int | None = None
    hire_date: date


class UserUpdate(BaseModel):
    """Partial update: only fields present in the body are changed (manager_id may be null)."""

    full_name: Name | None = None
    role: Role | None = None
    manager_id: int | None = None
    hire_date: date | None = None
    is_active: bool | None = None
    password: Annotated[str, StringConstraints(min_length=8, max_length=128)] | None = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------------------------------------------------------------- balance


class BalanceOut(BaseModel):
    earned: int
    adjustment: int
    used: int
    pending: int
    remaining: int
    available: int
    service_years: int


class AdjustmentCreate(BaseModel):
    days: int = Field(ge=-365, le=365)
    note: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=500)]


class AdjustmentOut(ORM):
    id: int
    days: int
    note: str
    created_by: UserBrief | None
    created_at: datetime


# ---------------------------------------------------------------- requests


class RequestActions(BaseModel):
    """What the current user may do now; computed by the domain rules (SPEC §4)."""

    can_decide: bool
    can_cancel: bool


class RequestOutBase(ORM):
    id: int
    user: UserBrief
    status: RequestStatus
    manager_decided_by: UserBrief | None
    manager_decided_at: datetime | None
    manager_note: str | None
    hr_decided_by: UserBrief | None
    hr_decided_at: datetime | None
    hr_note: str | None
    cancelled_at: datetime | None
    created_at: datetime
    actions: RequestActions


class LeaveRequestCreate(BaseModel):
    leave_type: LeaveType
    start_date: date
    end_date: date
    reason: ShortText | None = None


class LeaveRequestOut(RequestOutBase):
    leave_type: LeaveType
    start_date: date
    end_date: date
    working_days: int
    reason: str | None


class LeavePreviewOut(BaseModel):
    start_date: date
    end_date: date
    working_days: int


class AdvanceRequestCreate(BaseModel):
    amount: Decimal = Field(allow_inf_nan=False)
    reason: ShortText


class AdvanceRequestOut(RequestOutBase):
    amount: Decimal
    currency: str
    reason: str


class DecisionBody(BaseModel):
    note: ShortText | None = None


Scope = Literal["mine", "team", "actionable", "all"]


# ---------------------------------------------------------------- team / dashboard


class TeamMemberOut(BaseModel):
    user: UserBrief
    role: Role
    hire_date: date
    balance: BalanceOut


class OnLeaveOut(BaseModel):
    user: UserBrief
    leave_type: LeaveType
    start_date: date
    end_date: date


class DashboardSummaryOut(BaseModel):
    actionable_count: int
    pending_leave_count: int
    pending_advance_count: int
    pending_advance_total: Decimal
    approved_leave_days_this_month: int
    on_leave_today: list[OnLeaveOut]
    on_leave_this_week: list[OnLeaveOut]


# ---------------------------------------------------------------- holidays


class HolidayCreate(BaseModel):
    date: date
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)]


class HolidayOut(ORM):
    id: int
    date: date
    name: str
