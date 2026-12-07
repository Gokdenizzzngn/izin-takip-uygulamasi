from collections.abc import Callable

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import forbidden, unauthorized
from app.models import Role, User
from app.security import decode_access_token

_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise unauthorized()
    try:
        user_id = decode_access_token(credentials.credentials)
    except jwt.ExpiredSignatureError:
        raise unauthorized(
            "token_expired", "Oturumunuzun süresi doldu, tekrar giriş yapın."
        ) from None
    except jwt.PyJWTError:
        raise unauthorized("invalid_token", "Geçersiz oturum, tekrar giriş yapın.") from None

    user = db.get(User, user_id)
    # A user deactivated after login loses access immediately, not at token expiry.
    if user is None or not user.is_active:
        raise unauthorized("invalid_token", "Geçersiz oturum, tekrar giriş yapın.")
    return user


def require_roles(*roles: Role) -> Callable[..., User]:
    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise forbidden()
        return user

    return dependency
