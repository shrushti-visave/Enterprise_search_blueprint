from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.observability import tracing


def test_tracing_is_opt_in(monkeypatch) -> None:
    monkeypatch.setattr(
        tracing, "get_settings", lambda: Settings(otel_enabled=False)
    )
    app = FastAPI()
    tracing.configure_tracing(app)

    @app.get("/probe")
    async def probe() -> dict[str, bool]:
        return {"ok": True}

    with TestClient(app) as client:
        response = client.get("/probe")

    assert response.status_code == 200


def test_enabled_tracing_instruments_fastapi_without_exporter(
    monkeypatch,
) -> None:
    monkeypatch.setattr(
        tracing, "get_settings", lambda: Settings(otel_enabled=True)
    )
    app = FastAPI()
    tracing.configure_tracing(app)

    @app.get("/probe")
    async def probe() -> dict[str, bool]:
        return {"ok": True}

    with TestClient(app) as client:
        response = client.get("/probe")

    assert response.status_code == 200
    assert app._is_instrumented_by_opentelemetry is True
