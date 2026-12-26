from uuid import uuid4

import numpy as np
import pytest

from app.ingestion.models import (
    Chunk,
    DocumentMetadata,
    IngestionResult,
    SourceType,
)
from app.retrieval.models import SearchHit
from app.retrieval.reranker import CrossEncoderReranker
from app.retrieval.service import RetrievalService


class RecordingDenseRetriever:
    def __init__(self) -> None:
        self.indexed = []

    def index_document(self, document: IngestionResult) -> None:
        self.indexed.append(document.document_id)

    def search(
        self, query: str, top_k: int, principal=None
    ) -> list[SearchHit]:
        return []


class StaticRetriever:
    def __init__(self, hits: list[SearchHit]) -> None:
        self.hits = hits

    def index_document(self, document: IngestionResult) -> None:
        pass

    def search(
        self, query: str, top_k: int, principal=None
    ) -> list[SearchHit]:
        return self.hits[:top_k]


class FakeCrossEncoder:
    def predict(self, pairs, show_progress_bar: bool = False) -> np.ndarray:
        scores = {"shared": 0.4, "keyword only": 0.9, "dense only": 0.2}
        return np.asarray([scores[text] for _, text in pairs])


def test_retrieval_service_indexes_and_searches_bm25() -> None:
    service = RetrievalService()
    service.index_document(
        IngestionResult(
            document_id=uuid4(),
            checksum="1" * 64,
            source_type=SourceType.MARKDOWN,
            metadata=DocumentMetadata(
                title="Access Policy",
                department="Engineering",
                classification="Internal",
            ),
            chunk_count=1,
            chunks=[
                Chunk(
                    id=uuid4(),
                    chunk_index=0,
                    text="Privileged access requires MFA",
                    text_hash="2" * 64,
                    page_start=None,
                    page_end=None,
                    section="Authentication",
                )
            ],
        )
    )

    hits = service.search("MFA", mode="bm25", top_k=5)

    assert len(hits) == 1
    assert hits[0].title == "Access Policy"


def test_dense_retriever_is_lazy_and_backfills_existing_documents() -> None:
    dense = RecordingDenseRetriever()
    service = RetrievalService(dense_factory=lambda: dense)
    document = IngestionResult(
        document_id=uuid4(),
        checksum="3" * 64,
        source_type=SourceType.MARKDOWN,
        metadata=DocumentMetadata(
            title="Retention",
            department="Legal",
            classification="Internal",
        ),
        chunk_count=0,
        chunks=[],
    )
    service.index_document(document)

    assert service.dense is None
    assert dense.indexed == []
    assert service.search("retention", mode="dense", top_k=3) == []
    assert dense.indexed == [document.document_id]


def test_hybrid_fuses_candidates_then_reranks() -> None:
    def hit(text: str) -> SearchHit:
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

    shared = hit("shared")
    keyword_only = hit("keyword only")
    dense_only = hit("dense only")
    service = RetrievalService(
        bm25=StaticRetriever([shared, keyword_only]),
        dense=StaticRetriever([shared, dense_only]),
        reranker=CrossEncoderReranker(model=FakeCrossEncoder()),
        candidate_limit=3,
        rrf_k=60,
    )

    results = service.search("hybrid query", mode="hybrid", top_k=3)

    assert [result.chunk_id for result in results] == [
        keyword_only.chunk_id,
        shared.chunk_id,
        dense_only.chunk_id,
    ]
    assert results[0].rerank_score == pytest.approx(0.9)
    assert results[1].rrf_score == pytest.approx(2 / 61)
    assert results[1].rerank_score == pytest.approx(0.4)


@pytest.mark.parametrize("candidate_limit,rrf_k", [(0, 60), (51, 60), (2, 0)])
def test_hybrid_settings_reject_out_of_range_values(
    candidate_limit: int, rrf_k: int
) -> None:
    with pytest.raises(ValueError):
        RetrievalService(candidate_limit=candidate_limit, rrf_k=rrf_k)
