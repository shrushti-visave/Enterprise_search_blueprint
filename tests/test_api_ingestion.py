from fastapi.testclient import TestClient

from app.main import app


def test_ingest_markdown_endpoint() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/v1/documents/ingest",
            files={
                "file": ("policy.md", b"# Policy\n\nUse MFA.", "text/markdown")
            },
        )

    assert response.status_code == 200
    body = response.json()
    assert body["source_type"] == "markdown"
    assert body["chunk_count"] == 1


def test_ingest_empty_file_is_rejected() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/v1/documents/ingest",
            files={"file": ("empty.md", b"", "text/markdown")},
        )

    assert response.status_code == 422
