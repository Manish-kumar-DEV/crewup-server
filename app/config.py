from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Slice-1 config. DATABASE_URL defaults to a local SQLite file so the
    server runs with zero setup; point it at Postgres for anything beyond a
    single developer's machine (the schema uses no SQLite-only types)."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    database_url: str = "sqlite:///./crewup.db"
    jwt_secret: str = "dev-only-secret-change-me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 12
    # Embedded in issued session tokens as `reportEndpoint` — where the Mac
    # app POSTs the signed report when the interview finishes.
    public_base_url: str = "http://127.0.0.1:8000"


@lru_cache
def get_settings() -> Settings:
    return Settings()
