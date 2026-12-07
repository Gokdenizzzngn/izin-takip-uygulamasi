import enum


class Role(enum.StrEnum):
    EMPLOYEE = "EMPLOYEE"
    MANAGER = "MANAGER"
    HR = "HR"


class LeaveType(enum.StrEnum):
    ANNUAL = "ANNUAL"
    EXCUSE = "EXCUSE"
    UNPAID = "UNPAID"


class RequestStatus(enum.StrEnum):
    PENDING_MANAGER = "PENDING_MANAGER"
    PENDING_HR = "PENDING_HR"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"


PENDING_STATUSES = frozenset({RequestStatus.PENDING_MANAGER, RequestStatus.PENDING_HR})
