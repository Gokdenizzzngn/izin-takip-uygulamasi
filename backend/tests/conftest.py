"""Test fixtures.

Tests run against a real PostgreSQL database (`<db>_test` next to the dev DB by default, or
TEST_DATABASE_URL). The schema is built with Alembic migrations, so migrations are tested too.
Each test runs inside a transaction that is rolled back afterwards.
"""

import os

from sqlalchemy.engine import make_url

_dev_url = os.environ.get(
    "DATABASE_URL", "postgresql+psycopg://izin:izin@localhost:5433/izin_takip"
)
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", make_url(_dev_url).set(database="izin_takip_test").render_as_string(False)
)
# Must be set before any `app` import so settings/engine pick up the test database.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
# Test-only signing key (a developer's .env, if any, is not needed to run the tests).
os.environ.setdefault("JWT_SECRET", "test-only-jwt-secret-not-used-anywhere-else")

from collections.abc import Iterator  # noqa: E402

import pytest  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from alembic import command  # noqa: E402
from app.db import engine, get_db  # noqa: E402
from app.main import app  # noqa: E402

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _recreate_test_database() -> None:
    url = make_url(TEST_DATABASE_URL)
    admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        conn.execute(text(f'DROP DATABASE IF EXISTS "{url.database}" WITH (FORCE)'))
        conn.execute(text(f'CREATE DATABASE "{url.database}"'))
    admin.dispose()


@pytest.fixture(scope="session", autouse=True)
def _database() -> Iterator[None]:
    _recreate_test_database()
    cfg = Config(os.path.join(BACKEND_DIR, "alembic.ini"))
    command.upgrade(cfg, "head")
    yield
    engine.dispose()


@pytest.fixture
def db() -> Iterator[Session]:
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def client(db: Session) -> Iterator[TestClient]:
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
