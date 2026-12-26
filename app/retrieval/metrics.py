import math
from collections.abc import Sequence

from app.retrieval.models import RelevanceMetrics


def recall_at_k(
    retrieved_ids: Sequence[str], relevant_ids: set[str], k: int
) -> float:
    if k <= 0:
        raise ValueError("k must be positive")
    if not relevant_ids:
        return 0.0
    return len(set(retrieved_ids[:k]) & relevant_ids) / len(relevant_ids)


def reciprocal_rank(
    retrieved_ids: Sequence[str], relevant_ids: set[str]
) -> float:
    for rank, item_id in enumerate(retrieved_ids, start=1):
        if item_id in relevant_ids:
            return 1.0 / rank
    return 0.0


def precision_at_k(
    retrieved_ids: Sequence[str], relevant_ids: set[str], k: int
) -> float:
    if k <= 0:
        raise ValueError("k must be positive")
    if not retrieved_ids:
        return 0.0
    return len(set(retrieved_ids[:k]) & relevant_ids) / k


def context_precision_at_k(
    retrieved_ids: Sequence[str], relevant_ids: set[str], k: int
) -> float:
    retrieved = retrieved_ids[:k]
    if not retrieved:
        return 0.0
    return len(set(retrieved) & relevant_ids) / len(retrieved)


def ndcg_at_k(
    retrieved_ids: Sequence[str], relevant_ids: set[str], k: int
) -> float:
    if k <= 0:
        raise ValueError("k must be positive")
    if not relevant_ids:
        return 0.0
    dcg = sum(
        1.0 / math.log2(rank + 1)
        for rank, item_id in enumerate(retrieved_ids[:k], start=1)
        if item_id in relevant_ids
    )
    ideal_count = min(k, len(relevant_ids))
    ideal_dcg = sum(
        1.0 / math.log2(rank + 1) for rank in range(1, ideal_count + 1)
    )
    return dcg / ideal_dcg if ideal_dcg else 0.0


def evaluate_ranking(
    retrieved_ids: Sequence[str], relevant_ids: set[str], k: int = 10
) -> RelevanceMetrics:
    return RelevanceMetrics(
        recall_at_k=recall_at_k(retrieved_ids, relevant_ids, k),
        mrr=reciprocal_rank(retrieved_ids, relevant_ids),
        precision_at_k=precision_at_k(retrieved_ids, relevant_ids, k),
        ndcg_at_k=ndcg_at_k(retrieved_ids, relevant_ids, k),
        hit_rate_at_k=float(bool(set(retrieved_ids[:k]) & relevant_ids)),
        context_precision=context_precision_at_k(
            retrieved_ids, relevant_ids, k
        ),
        context_recall=recall_at_k(retrieved_ids, relevant_ids, k),
    )
