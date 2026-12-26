from functools import lru_cache
from typing import Literal
from urllib.parse import quote

from pydantic import Field, SecretStr, computed_field, model_validator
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
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_model_revision: str = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
    embedding_cache_dir: str = ".cache/huggingface"
    qdrant_collection: str = "enterprise_chunks"
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L6-v2"
    reranker_model_revision: str = "233902d25c440f23af6f7d6e94d2946bac0bee0a"
    retrieval_candidate_limit: int = Field(default=20, ge=1, le=50)
    rrf_k: int = Field(default=60, ge=1)
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    llm_api_key: SecretStr = SecretStr("")
    llm_timeout_seconds: float = Field(default=30.0, gt=0, le=180)
    jwt_secret: SecretStr = SecretStr("")
    jwt_issuer: str | None = None
    jwt_audience: str | None = None
    otel_enabled: bool = False
    otel_service_name: str = "enterprise-search-2"
    otel_exporter_otlp_endpoint: str | None = None

    @model_validator(mode="after")
    def reject_default_production_password(self) -> "Settings":
        if self.app_env == "production" and self.postgres_password in {
            "",
            "change-me",
        }:
            raise ValueError("POSTGRES_PASSWORD must be changed in production")
        if (
            self.app_env == "production"
            and len(self.jwt_secret.get_secret_value()) < 32
        ):
            raise ValueError(
                "JWT_SECRET must be at least 32 characters in production"
            )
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
