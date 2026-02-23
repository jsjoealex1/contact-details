"""Application configuration from environment."""
import os
from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_env: str = "prod"
    secret_key: str = "change_me"
    database_url: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/sample"
    default_country: str = "GB"
    cors_allow_origins: str = "*"
    admin_token: str | None = None

    model_config = {"env_file": ".env", "extra": "ignore"}

    @field_validator("database_url", mode="before")
    @classmethod
    def _normalize_database_url(cls, v: str) -> str:
        # Render commonly provides `postgres://...`; SQLAlchemy expects `postgresql://...`.
        # Also make the driver explicit for consistency with local docs.
        if isinstance(v, str):
            if v.startswith("postgres://"):
                v = "postgresql+psycopg2://" + v[len("postgres://") :]
            elif v.startswith("postgresql://"):
                v = "postgresql+psycopg2://" + v[len("postgresql://") :]
        return v

    @property
    def cors_origins_list(self) -> list[str]:
        if self.cors_allow_origins == "*":
            return ["*"]
        return [o.strip() for o in self.cors_allow_origins.split(",")]


@lru_cache
def get_settings() -> Settings:
    return Settings()
