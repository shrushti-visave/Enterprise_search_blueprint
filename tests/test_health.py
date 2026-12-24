from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.db.session import get_db_session
from app.main import app


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def test_liveness_does_not_require_database(client: TestClient) -> None:
    response = client.get("/live")

    assert response.status_code == 200
    assert response.json() == {"status": "alive"}


def test_readiness_checks_database() -> None:
    session = AsyncMock()

    async def override_db_session():
        yield session

    app.dependency_overrides[get_db_session] = override_db_session
    try:
        with TestClient(app) as test_client:
            response = test_client.get("/ready")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {"status": "ready", "database": "connected"}
    session.execute.assert_awaited_once()


def test_readiness_returns_503_when_database_fails() -> None:
    session = AsyncMock()
    session.execute.side_effect = RuntimeError("database unavailable")

    async def override_db_session():
        yield session

    app.dependency_overrides[get_db_session] = override_db_session
    try:
        with TestClient(app) as test_client:
            response = test_client.get("/ready")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503
    assert response.json() == {
        "detail": {"status": "not_ready", "database": "disconnected"}
    }
