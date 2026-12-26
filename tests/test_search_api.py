from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.api.routes import documents as documents_route
from app.api.routes import search as search_route
from app.core.config import Settings
from app.ingestion.models import (
    Chunk,
    DocumentMetadata,
    IngestionResult,
    SourceType,
)
from app.ingestion.service import IngestionService
from app.main import app
from app.retrieval.models import SearchHit
from app.retrieval.service import RetrievalService
from app.security import auth
from app.security.auth import get_current_principal


def test_search_api_returns_bm25_hits(monkeypatch) -> None:
    service = RetrievalService()
    document_id = uuid4()
    service.index_document(
        IngestionResult(
            document_id=document_id,
            checksum="9" * 64,
            source_type=SourceType.MARKDOWN,
            metadata=DocumentMetadata(
                title="Privileged Access",
                department="Engineering",
                classification="Internal",
            ),
            tenant_id="test-tenant",
            owner_id="other-user",
            access_department="Engineering",
            chunk_count=1,
            chunks=[
                Chunk(
                    id=uuid4(),
                    chunk_index=0,
                    text="Privileged accounts require MFA",
                    text_hash="8" * 64,
                    page_start=None,
                    page_end=None,
                    section="Authentication",
                )
            ],
        )
    )
    monkeypatch.setattr(search_route, "retrieval_service", service)

    with TestClient(app) as client:
        response = client.post(
            "/v1/search",
            json={"query": "MFA", "mode": "bm25", "top_k": 5},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "bm25"
    assert body["results"][0]["document_id"] == str(document_id)
    assert body["results"][0]["section"] == "Authentication"


def test_search_api_bounds_top_k() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/v1/search",
            json={"query": "MFA", "mode": "bm25", "top_k": 51},
        )

    assert response.status_code == 422


def test_ingested_document_is_searchable(monkeypatch) -> None:
    retrieval = RetrievalService()
    monkeypatch.setattr(documents_route, "service", IngestionService())
    monkeypatch.setattr(documents_route, "retrieval_service", retrieval)
    monkeypatch.setattr(search_route, "retrieval_service", retrieval)

    with TestClient(app) as client:
        ingest_response = client.post(
            "/v1/documents/ingest",
            files={
                "file": (
                    "access.md",
                    b"# Access\n\nPrivileged accounts require MFA.",
                    "text/markdown",
                )
            },
            data={
                "title": "Access Standard",
                "department": "Engineering",
                "classification": "Internal",
            },
        )
        search_response = client.post(
            "/v1/search",
            json={"query": "MFA", "mode": "bm25", "top_k": 5},
        )

    assert ingest_response.status_code == 200
    assert search_response.status_code == 200
    assert search_response.json()["results"][0]["title"] == "Access Standard"


def test_search_api_rejects_whitespace_query() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/v1/search",
            json={"query": "   ", "mode": "bm25", "top_k": 5},
        )

    assert response.status_code == 422


def test_search_api_accepts_hybrid_mode(monkeypatch) -> None:
    class EmptyHybridSearch:
        def search(
            self, query: str, mode: str, top_k: int, principal=None
        ) -> list[SearchHit]:
            assert mode == "hybrid"
            return []

    monkeypatch.setattr(search_route, "retrieval_service", EmptyHybridSearch())
    with TestClient(app) as client:
        response = client.post(
            "/v1/search",
            json={"query": "policy search", "mode": "hybrid", "top_k": 5},
        )

    assert response.status_code == 200
    assert response.json() == {
        "query": "policy search",
        "mode": "hybrid",
        "results": [],
    }


def test_search_api_requires_bearer_token() -> None:
    app.dependency_overrides.pop(get_current_principal, None)
    with TestClient(app) as client:
        response = client.post(
            "/v1/search",
            json={"query": "policy", "mode": "bm25", "top_k": 5},
        )

    assert response.status_code == 401


def test_search_api_rejects_client_supplied_roles() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/v1/search",
            json={
                "query": "policy",
                "mode": "bm25",
                "top_k": 5,
                "roles": ["admin"],
                "tenant_id": "other-tenant",
            },
        )

    assert response.status_code == 422


def test_signed_jwt_scopes_search_to_claimed_tenant(monkeypatch) -> None:
    app.dependency_overrides.pop(get_current_principal, None)
    secret = "test-jwt-secret-with-at-least-thirty-two-bytes"
    monkeypatch.setattr(
        auth, "get_settings", lambda: Settings(jwt_secret=SecretStr(secret))
    )
    service = RetrievalService()
    document_id = uuid4()
    service.index_document(
        IngestionResult(
            document_id=document_id,
            checksum="4" * 64,
            source_type=SourceType.MARKDOWN,
            metadata=DocumentMetadata(
                title="Tenant A Access Policy",
                department="Legal",
                classification="Internal",
            ),
            tenant_id="tenant-a",
            owner_id="other-user",
            access_roles={"legal"},
            access_department="Finance",
            chunk_count=1,
            chunks=[
                Chunk(
                    id=uuid4(),
                    chunk_index=0,
                    text="Confidential case access is controlled",
                    text_hash="5" * 64,
                    page_start=None,
                    page_end=None,
                    section="Access",
                )
            ],
        )
    )
    monkeypatch.setattr(search_route, "retrieval_service", service)
    token = jwt.encode(
        {
            "sub": "legal-user",
            "tenant_id": "tenant-a",
            "roles": ["legal"],
            "clearance": "Internal",
            "exp": datetime.now(UTC) + timedelta(minutes=5),
        },
        secret,
        algorithm="HS256",
    )

    with TestClient(app) as client:
        response = client.post(
            "/v1/search",
            headers={"Authorization": f"Bearer {token}"},
            json={"query": "case access", "mode": "bm25", "top_k": 5},
        )

    assert response.status_code == 200
    assert response.json()["results"][0]["document_id"] == str(document_id)
