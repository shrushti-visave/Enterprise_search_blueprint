from uuid import uuid4

import pytest

from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.models import SearchHit


def make_hit(text: str) -> SearchHit:
    return SearchHit(
        chunk_id=uuid4(),
        document_id=uuid4(),
        title=text,
        department="Engineering",
        classification="Internal",
        text=text,
        page_start=None,
        page_end=None,
        section=None,
        score=0.0,
    )


def test_rrf_combines_rankings_and_keeps_provenance() -> None:
    shared = make_hit("shared")
    bm25_only = make_hit("keyword match")
    dense_only = make_hit("semantic match")

    results = reciprocal_rank_fusion(
        [[shared, bm25_only], [shared, dense_only]],
        top_k=3,
        rrf_k=60,
    )

    assert results[0].chunk_id == shared.chunk_id
    assert results[0].rrf_score == pytest.approx(2 / 61)
    assert results[0].rerank_score is None
    assert len({hit.chunk_id for hit in results}) == 3


def test_rrf_deduplicates_chunks_and_uses_stable_tie_break() -> None:
    left = make_hit("left")
    right = make_hit("right")
    rankings = [[left, right], [right, left]]

    first = reciprocal_rank_fusion(rankings, top_k=2, rrf_k=10)
    second = reciprocal_rank_fusion(rankings, top_k=2, rrf_k=10)

    assert [hit.chunk_id for hit in first] == [hit.chunk_id for hit in second]
    assert len({hit.chunk_id for hit in first}) == 2


@pytest.mark.parametrize("top_k,rrf_k", [(0, 60), (2, 0)])
def test_rrf_rejects_non_positive_parameters(top_k: int, rrf_k: int) -> None:
    with pytest.raises(ValueError):
        reciprocal_rank_fusion([], top_k=top_k, rrf_k=rrf_k)
