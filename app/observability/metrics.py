from prometheus_client import CollectorRegistry, Counter, Histogram

registry = CollectorRegistry(auto_describe=True)

OPERATIONS = Counter(
    "enterprise_search_operations_total",
    "Completed API operations by operation, mode and outcome.",
    ["operation", "mode", "outcome"],
    registry=registry,
)
LATENCY = Histogram(
    "enterprise_search_operation_duration_seconds",
    "API operation duration in seconds.",
    ["operation", "mode"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 30),
    registry=registry,
)
RESULT_COUNTS = Histogram(
    "enterprise_search_result_count",
    "Number of retrieved chunks returned by search/answer operations.",
    ["operation", "mode"],
    buckets=(0, 1, 3, 5, 10, 20, 50),
    registry=registry,
)


def record_operation(
    operation: str,
    mode: str,
    outcome: str,
    duration_seconds: float,
    result_count: int = 0,
) -> None:
    OPERATIONS.labels(operation, mode, outcome).inc()
    LATENCY.labels(operation, mode).observe(max(duration_seconds, 0.0))
    RESULT_COUNTS.labels(operation, mode).observe(max(result_count, 0))
