from fastapi.testclient import TestClient

from app.api.routes import documents
from app.main import app


def test_ingest_markdown_endpoint() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/v1/documents/ingest",
            files={
                "file": ("policy.md", b"# Policy\n\nUse MFA.", "text/markdown")
            },
            data={
                "title": "Policy",
                "department": "Engineering",
                "classification": "Internal",
            },
        )

    assert response.status_code == 200
    body = response.json()
    assert body["source_type"] == "markdown"
    assert body["chunk_count"] == 1
    assert body["metadata"]["department"] == "Engineering"


def test_ingest_empty_file_is_rejected() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/v1/documents/ingest",
            files={"file": ("empty.md", b"", "text/markdown")},
            data={
                "title": "Empty",
                "department": "Engineering",
                "classification": "Internal",
            },
        )

    assert response.status_code == 422


def test_ingest_rejects_file_over_size_limit(monkeypatch) -> None:
    monkeypatch.setattr(documents, "MAX_UPLOAD_BYTES", 3)
    with TestClient(app) as client:
        response = client.post(
            "/v1/documents/ingest",
            files={"file": ("large.md", b"1234", "text/markdown")},
            data={
                "title": "Large",
                "department": "Engineering",
                "classification": "Internal",
            },
        )

    assert response.status_code == 413


def test_ingest_rejects_malformed_pdf() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/v1/documents/ingest",
            files={"file": ("broken.pdf", b"not a PDF", "application/pdf")},
            data={
                "title": "Broken",
                "department": "Engineering",
                "classification": "Internal",
            },
        )

    assert response.status_code == 422
