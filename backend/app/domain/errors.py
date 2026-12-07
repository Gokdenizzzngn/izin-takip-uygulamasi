"""Domain errors. The API layer maps them to HTTP: PermissionDenied 403, InvalidState 409,
RuleViolation 422 (SPEC §8)."""


class DomainError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class PermissionDenied(DomainError):
    """The actor may not perform this action on this resource."""


class InvalidState(DomainError):
    """The action conflicts with the current state (wrong step, finished request, overlap...)."""


class RuleViolation(DomainError):
    """The input breaks a business rule (dates, balance, amount...)."""
