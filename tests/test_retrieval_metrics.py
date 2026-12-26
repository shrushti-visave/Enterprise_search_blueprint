import pytest

from app.retrieval.metrics import (
    context_precision_at_k,
    evaluate_ranking,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
)


def test_recall_at_k_uses_labeled_relevant_chunks() -> None:
    assert recall_at_k(["a", "b", "c"], {"b", "d"}, 2) == 0.5


def test_reciprocal_rank_uses_first_relevant_rank() -> None:
    assert reciprocal_rank(["x", "b", "a"], {"a", "b"}) == 0.5


def test_metrics_handle_unanswerable_gold_set() -> None:
    metrics = evaluate_ranking(["a", "b"], set(), k=2)

    assert metrics.recall_at_k == 0.0
    assert metrics.mrr == 0.0
    assert metrics.ndcg_at_k == 0.0
    assert metrics.hit_rate_at_k == 0.0


def test_recall_rejects_non_positive_k() -> None:
    with pytest.raises(ValueError, match="positive"):
        recall_at_k(["a"], {"a"}, 0)


def test_precision_and_ndcg_penalize_irrelevant_context() -> None:
    retrieved = ["irrelevant", "relevant"]

    assert precision_at_k(retrieved, {"relevant"}, 2) == 0.5
    assert ndcg_at_k(retrieved, {"relevant"}, 2) == pytest.approx(
        1 / 1.584962500721156
    )
    assert context_precision_at_k(retrieved, {"relevant"}, 2) == 0.5
