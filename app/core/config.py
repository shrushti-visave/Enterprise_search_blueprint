from functools import lru_cache
from typing import Literal
from urllib.parse import quote

from pydantic import Field, computed_field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="forbid")

    app_name: str = "enterprise-search-2"
    app_env: Literal["local", "test", "production"] = "local"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = (
        "INFO"
    )

    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "enterprise_search"
    postgres_user: str = "enterprise"
    postgres_password: str = "change-me"
    database_pool_size: int = Field(default=10, ge=1)

    @model_validator(mode="after")
    def reject_default_production_password(self) -> "Settings":
        if self.app_env == "production" and self.postgres_password in {
            "",
            "change-me",
        }:
            raise ValueError("POSTGRES_PASSWORD must be changed in production")
        return self

    @computed_field
    @property
    def async_database_url(self) -> str:
        user = quote(self.postgres_user, safe="")
        password = quote(self.postgres_password, safe="")
        database = quote(self.postgres_db, safe="")
        return (
            f"postgresql+asyncpg://{user}:{password}"
            f"@{self.postgres_host}:{self.postgres_port}/{database}"
        )

    @computed_field
    @property
    def sync_database_url(self) -> str:
        user = quote(self.postgres_user, safe="")
        password = quote(self.postgres_password, safe="")
        database = quote(self.postgres_db, safe="")
        return (
            f"postgresql+psycopg://{user}:{password}"
            f"@{self.postgres_host}:{self.postgres_port}/{database}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
