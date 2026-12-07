from datetime import timedelta

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import require_roles
from app.models import Role, User
from app.security import create_access_token, decode_access_token
from tests.factories import PASSWORD, auth_header, make_user

# ---------------------------------------------------------------- login


def test_login_returns_token_for_the_user(client, db: Session):
    user = make_user(db, role=Role.MANAGER, email="mgr@example.com")

    response = client.post(
        "/api/auth/login", json={"email": "mgr@example.com", "password": PASSWORD}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert decode_access_token(body["access_token"]) == user.id
    assert body["user"]["email"] == "mgr@example.com"
    assert body["user"]["role"] == "MANAGER"
    assert "password_hash" not in body["user"]


def test_login_email_is_case_insensitive(client, db: Session):
    make_user(db, email="ali@example.com")

    response = client.post(
        "/api/auth/login", json={"email": "ALI@Example.com", "password": PASSWORD}
    )

    assert response.status_code == 200


def test_wrong_password_and_unknown_email_give_the_same_401(client, db: Session):
    make_user(db, email="ali@example.com")

    wrong_pw = client.post("/api/auth/login", json={"email": "ali@example.com", "password": "nope"})
    unknown = client.post(
        "/api/auth/login", json={"email": "who@example.com", "password": PASSWORD}
    )

    assert wrong_pw.status_code == unknown.status_code == 401
    assert wrong_pw.json() == unknown.json()
    assert wrong_pw.json()["detail"]["code"] == "invalid_credentials"


def test_inactive_user_cannot_log_in(client, db: Session):
    make_user(db, email="gone@example.com", is_active=False)

    response = client.post(
        "/api/auth/login", json={"email": "gone@example.com", "password": PASSWORD}
    )

    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "user_inactive"


def test_login_validation_error_uses_uniform_error_shape(client):
    response = client.post("/api/auth/login", json={"email": "not-an-email", "password": "x"})

    assert response.status_code == 422
    detail = response.json()["detail"]
    assert detail["code"] == "validation_error"
    assert detail["errors"][0]["loc"] == ["body", "email"]


# ---------------------------------------------------------------- /me and token checks


def test_me_returns_current_user(client, db: Session):
    user = make_user(db, role=Role.HR)

    response = client.get("/api/auth/me", headers=auth_header(user))

    assert response.status_code == 200
    assert response.json()["id"] == user.id
    assert response.json()["role"] == "HR"


@pytest.mark.parametrize(
    ("headers", "code"),
    [
        ({}, "not_authenticated"),
        ({"Authorization": "Bearer not-a-jwt"}, "invalid_token"),
        ({"Authorization": "Basic abc"}, "not_authenticated"),
    ],
)
def test_me_rejects_missing_or_malformed_token(client, headers, code):
    response = client.get("/api/auth/me", headers=headers)

    assert response.status_code == 401
    assert response.json()["detail"]["code"] == code


def test_me_rejects_expired_token(client, db: Session):
    user = make_user(db)
    token = create_access_token(user.id, expires_delta=timedelta(seconds=-1))

    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401
    assert response.json()["detail"]["code"] == "token_expired"


def test_me_rejects_token_signed_with_another_secret(client, db: Session, monkeypatch):
    user = make_user(db)
    from app.config import get_settings

    monkeypatch.setattr(get_settings(), "jwt_secret", "attacker-secret-that-is-long-enough-32b")
    forged = create_access_token(user.id)
    monkeypatch.undo()

    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {forged}"})

    assert response.status_code == 401
    assert response.json()["detail"]["code"] == "invalid_token"


def test_user_deactivated_after_login_loses_access(client, db: Session):
    user = make_user(db)
    headers = auth_header(user)
    assert client.get("/api/auth/me", headers=headers).status_code == 200

    user.is_active = False
    db.flush()

    assert client.get("/api/auth/me", headers=headers).status_code == 401


# ---------------------------------------------------------------- role guard


@pytest.fixture
def role_client(db: Session):
    """A throwaway app exercising the real require_roles dependency."""
    app = FastAPI()

    @app.get("/hr-only")
    def hr_only(user: User = Depends(require_roles(Role.HR))) -> dict[str, int]:
        return {"id": user.id}

    @app.get("/managers")
    def managers(user: User = Depends(require_roles(Role.MANAGER, Role.HR))) -> dict[str, int]:
        return {"id": user.id}

    app.dependency_overrides[get_db] = lambda: db
    return TestClient(app)


@pytest.mark.parametrize(
    ("role", "hr_only", "managers"),
    [
        (Role.EMPLOYEE, 403, 403),
        (Role.MANAGER, 403, 200),
        (Role.HR, 200, 200),
    ],
)
def test_require_roles_matrix(role_client, db: Session, role, hr_only, managers):
    user = make_user(db, role=role)
    headers = auth_header(user)

    assert role_client.get("/hr-only", headers=headers).status_code == hr_only
    assert role_client.get("/managers", headers=headers).status_code == managers


def test_require_roles_without_token_is_401_not_403(role_client):
    assert role_client.get("/hr-only").status_code == 401
