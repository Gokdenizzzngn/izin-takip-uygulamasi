"""Test data helpers."""

from datetime import date
from itertools import count

from sqlalchemy.orm import Session

from app.models import Role, User
from app.security import create_access_token, hash_password

PASSWORD = "Secret-123"
# bcrypt is deliberately slow; hash once per test session.
_PASSWORD_HASH = hash_password(PASSWORD)
_seq = count(1)


def make_user(
    db: Session,
    *,
    role: Role = Role.EMPLOYEE,
    manager: User | None = None,
    hire_date: date = date(2020, 1, 1),
    is_active: bool = True,
    email: str | None = None,
    full_name: str | None = None,
) -> User:
    n = next(_seq)
    user = User(
        email=email or f"user{n}@example.com",
        full_name=full_name or f"Test User {n}",
        password_hash=_PASSWORD_HASH,
        role=role,
        manager_id=manager.id if manager else None,
        hire_date=hire_date,
        is_active=is_active,
    )
    db.add(user)
    db.flush()
    return user


def auth_header(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}
