"""Uniform API errors: every error body is {"detail": {"code": ..., "message": ...}} (SPEC §8)."""

from fastapi import HTTPException, status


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
