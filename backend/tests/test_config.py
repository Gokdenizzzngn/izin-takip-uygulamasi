"""Secrets come from the environment only (CLAUDE.md): no usable default in code."""

import logging

import pytest

from app.config import Settings, check_secrets

VALID = "x" * 32


def test_settings_have_no_secret_defaults(monkeypatch):
    for name in ("JWT_SECRET", "SEED_PASSWORD"):
        monkeypatch.delenv(name, raising=False)
    s = Settings(_env_file=None)
    assert s.jwt_secret is None
    assert s.seed_password is None


def test_app_refuses_to_start_without_a_jwt_secret():
    with pytest.raises(RuntimeError, match="JWT_SECRET"):
        check_secrets(Settings(_env_file=None, jwt_secret=None))


def test_short_jwt_secret_is_rejected():
    with pytest.raises(RuntimeError, match="32"):
        check_secrets(Settings(_env_file=None, jwt_secret="too-short"))


def test_dev_placeholder_secret_is_allowed_but_loudly_reported(caplog):
    with caplog.at_level(logging.WARNING):
        check_secrets(Settings(_env_file=None, jwt_secret="dev-insecure-" + VALID))
    assert "dev-insecure" in caplog.text


def test_real_secret_passes_silently(caplog):
    with caplog.at_level(logging.WARNING):
        check_secrets(Settings(_env_file=None, jwt_secret=VALID))
    assert caplog.text == ""
