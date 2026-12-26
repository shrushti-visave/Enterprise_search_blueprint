from fastapi.testclient import TestClient

from app.answering.provider import ProviderConfigurationError
from app.api.routes import answers as answer_route
from app.main import app
from app.security.auth import get_current_principal


class NoEvidenceService:
    async def answer(self, query, mode, top_k, principal=None):
        from uuid import uuid4

        from app.answering.models import AnswerResponse

        return AnswerResponse(
            answer="Not enough evidence.",
            citations=[],
            abstained=True,
            trace_id=uuid4(),
            retrieval_mode=mode,
        )


def test_answer_api_returns_abstention(monkeypatch) -> None:
    monkeypatch.setattr(answer_route, "answer_service", NoEvidenceService())
    with TestClient(app) as client:
        response = client.post("/v1/answer", json={"query": "Unknown"})

    assert response.status_code == 200
    assert response.json()["abstained"] is True
    assert response.json()["citations"] == []


def test_provider_error_does_not_expose_secret(monkeypatch) -> None:
    class BrokenService:
        async def answer(self, query, mode, top_k, principal=None):
            raise ProviderConfigurationError("provider missing")

    monkeypatch.setattr(answer_route, "answer_service", BrokenService())
    with TestClient(app) as client:
        response = client.post("/v1/answer", json={"query": "Unknown"})

    assert response.status_code == 503
    assert "secret" not in response.text.lower()


def test_answer_api_requires_bearer_token() -> None:
    app.dependency_overrides.pop(get_current_principal, None)
    with TestClient(app) as client:
        response = client.post("/v1/answer", json={"query": "Unknown"})

    assert response.status_code == 401
