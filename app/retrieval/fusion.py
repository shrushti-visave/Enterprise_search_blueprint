from collections.abc import Sequence

from app.retrieval.models import SearchHit


def reciprocal_rank_fusion(
    rankings: Sequence[Sequence[SearchHit]],
    *,
    top_k: int,
    rrf_k: int = 60,
) -> list[SearchHit]:
    if top_k <= 0:
        raise ValueError("top_k must be positive")
    if rrf_k <= 0:
        raise ValueError("rrf_k must be positive")

    fused_scores: dict[str, float] = {}
    hit_by_id: dict[str, SearchHit] = {}

    for ranking in rankings:
        for rank, hit in enumerate(ranking, start=1):
            key = str(hit.chunk_id)
            fused_scores[key] = fused_scores.get(key, 0.0) + 1.0 / (
                rrf_k + rank
            )
            hit_by_id.setdefault(key, hit)

    ordered_ids = sorted(
        fused_scores,
        key=lambda key: (-fused_scores[key], key),
    )
    return [
        hit_by_id[key].model_copy(
            update={
                "score": fused_scores[key],
                "rrf_score": fused_scores[key],
                "rerank_score": None,
            }
        )
        for key in ordered_ids[:top_k]
    ]
