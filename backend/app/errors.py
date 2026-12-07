"""Uniform API errors: every error body is {"detail": {"code": ..., "message": ...}} (SPEC §8)."""

from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse

from app.domain.errors import DomainError, InvalidState, PermissionDenied, RuleViolation


class ApiError(HTTPException):
    def __init__(
        self, status_code: int, code: str, message: str, headers: dict[str, str] | None = None
    ):
        super().__init__(
            status_code=status_code, detail={"code": code, "message": message}, headers=headers
        )


def unauthorized(
    code: str = "not_authenticated", message: str = "Oturum açmanız gerekiyor."
) -> ApiError:
    return ApiError(status.HTTP_401_UNAUTHORIZED, code, message, {"WWW-Authenticate": "Bearer"})


def forbidden(code: str = "forbidden", message: str = "Bu işlem için yetkiniz yok.") -> ApiError:
    return ApiError(status.HTTP_403_FORBIDDEN, code, message)


def not_found(message: str = "Kayıt bulunamadı.") -> ApiError:
    return ApiError(status.HTTP_404_NOT_FOUND, "not_found", message)


def conflict(code: str, message: str) -> ApiError:
    return ApiError(status.HTTP_409_CONFLICT, code, message)


def unprocessable(code: str, message: str) -> ApiError:
    return ApiError(status.HTTP_422_UNPROCESSABLE_CONTENT, code, message)


_DOMAIN_STATUS: dict[type[DomainError], int] = {
    PermissionDenied: status.HTTP_403_FORBIDDEN,
    InvalidState: status.HTTP_409_CONFLICT,
    RuleViolation: status.HTTP_422_UNPROCESSABLE_CONTENT,
}


async def domain_error_handler(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, DomainError)
    code = next(
        (s for cls, s in _DOMAIN_STATUS.items() if isinstance(exc, cls)),
        status.HTTP_400_BAD_REQUEST,
    )
    return JSONResponse(
        status_code=code, content={"detail": {"code": exc.code, "message": exc.message}}
    )
