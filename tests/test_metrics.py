from fastapi.testclient import TestClient
from prometheus_client import generate_latest

from app.main import app
from app.observability.metrics import record_operation, registry


def test_metrics_include_low_cardinality_operation_fields() -> None:
    record_operation("search", "hybrid", "ok", 0.012, result_count=3)

    output = generate_latest(registry).decode("utf-8")

    assert 'operation="search"' in output
    assert 'mode="hybrid"' in output
    assert 'outcome="ok"' in output
    assert "query" not in output


def test_metrics_endpoint_exposes_prometheus_text() -> None:
    with TestClient(app) as client:
        response = client.get("/metrics")

    assert response.status_code == 200
    assert "enterprise_search_operations_total" in response.text
