import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_database_urls_are_derived_from_components() -> None:
    settings = Settings(
        postgres_host="database",
        postgres_port=5432,
        postgres_db="search",
        postgres_user="tester",
        postgres_password="secret",
    )

    assert (
        settings.async_database_url
        == "postgresql+asyncpg://tester:secret@database:5432/search"
    )
    assert (
        settings.sync_database_url
        == "postgresql+psycopg://tester:secret@database:5432/search"
    )


def test_database_url_escapes_credentials() -> None:
    settings = Settings(
        postgres_user="test user",
        postgres_password="p@ss/word",
        postgres_db="search db",
    )

    assert "test%20user" in settings.async_database_url
    assert "p%40ss%2Fword" in settings.async_database_url
    assert "search%20db" in settings.async_database_url


def test_production_rejects_default_password() -> None:
    with pytest.raises(ValidationError, match="changed in production"):
        Settings(app_env="production", postgres_password="change-me")
