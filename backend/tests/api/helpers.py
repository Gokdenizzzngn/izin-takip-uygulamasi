from datetime import date

from fastapi.testclient import TestClient
from httpx2 import Response

from app.models import User
from tests.factories import auth_header

LEAVE = "/api/leave-requests"
ADVANCE = "/api/advance-requests"


def post_leave(
    client: TestClient,
    user: User,
    start: date,
    end: date,
    leave_type: str = "ANNUAL",
    reason: str | None = None,
) -> Response:
    body = {
        "leave_type": leave_type,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "reason": reason,
    }
    return client.post(LEAVE, json=body, headers=auth_header(user))


def post_advance(
    client: TestClient, user: User, amount: str = "2500.50", reason="Kira"
) -> Response:
    return client.post(
        ADVANCE, json={"amount": amount, "reason": reason}, headers=auth_header(user)
    )


def act(
    client: TestClient, user: User, base: str, request_id: int, action: str, note: str | None = None
) -> Response:
    body = {"note": note} if note is not None else None
    return client.post(f"{base}/{request_id}/{action}", json=body, headers=auth_header(user))


def get(client: TestClient, user: User, url: str, **params) -> Response:
    return client.get(url, headers=auth_header(user), params=params)


def ok(response: Response, status: int = 200) -> dict:
    assert response.status_code == status, response.text
    return response.json()


def error_code(response: Response, status: int) -> str:
    assert response.status_code == status, response.text
    return response.json()["detail"]["code"]
