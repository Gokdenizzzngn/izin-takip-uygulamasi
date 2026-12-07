from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://izin:izin@localhost:5433/izin_takip"
    jwt_secret: str = "dev-insecure-jwt-secret-change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 8 * 60
    # Business "today" is evaluated in this timezone (SPEC §5.4).
    timezone: str = "Europe/Istanbul"
    # Password assigned to seeded demo users.
    seed_password: str = "Demo123!"


@lru_cache
def get_settings() -> Settings:
    return Settings()
