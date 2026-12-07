import logging
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

log = logging.getLogger(__name__)

MIN_JWT_SECRET_BYTES = 32  # HS256 key should be at least as long as the hash output


class Settings(BaseSettings):
    # Repo-root .env (used by docker compose) when run from backend/, then a local one.
    model_config = SettingsConfigDict(env_file=("../.env", ".env"), extra="ignore")

    database_url: str = "postgresql+psycopg://izin:izin@localhost:5433/izin_takip"
    # Secrets have no default in code (CLAUDE.md): they come from the environment / .env.
    jwt_secret: str | None = None
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 8 * 60
    # Business "today" is evaluated in this timezone (SPEC §5.4).
    timezone: str = "Europe/Istanbul"
    # Password assigned to seeded demo users (only needed by the seed script).
    seed_password: str | None = None


def check_secrets(settings: Settings) -> None:
    """Fail fast at startup instead of signing tokens with a missing or weak key."""
    secret = settings.jwt_secret
    if not secret:
        raise RuntimeError("JWT_SECRET is not set (see .env.example).")
    if len(secret.encode()) < MIN_JWT_SECRET_BYTES:
        raise RuntimeError(f"JWT_SECRET must be at least {MIN_JWT_SECRET_BYTES} bytes.")
    if secret.startswith("dev-insecure"):
        log.warning(
            "JWT_SECRET is the public dev-insecure placeholder: never use it in production."
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
