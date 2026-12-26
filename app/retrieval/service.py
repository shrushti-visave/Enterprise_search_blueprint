from collections.abc import Callable
from threading import RLock

from app.core.config import get_settings
from app.ingestion.models import IngestionResult
from app.retrieval.bm25 import BM25Retriever
from app.retrieval.dense import DenseRetriever
from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.models import RetrievalMode, SearchHit
from app.retrieval.protocols import Reranker
from app.retrieval.reranker import CrossEncoderReranker
from app.security.models import Principal


class RetrievalService:
    def __init__(
        self,
        bm25: BM25Retriever | None = None,
        dense: DenseRetriever | None = None,
        dense_factory: Callable[[], DenseRetriever] = DenseRetriever,
        reranker: Reranker | None = None,
        reranker_factory: Callable[[], Reranker] = CrossEncoderReranker,
        candidate_limit: int | None = None,
        rrf_k: int | None = None,
    ) -> None:
        self.bm25 = bm25 or BM25Retriever()
        self.dense = dense
        self._dense_factory = dense_factory
        self.reranker = reranker
        self._reranker_factory = reranker_factory
        settings = get_settings()
        self.candidate_limit = (
            settings.retrieval_candidate_limit
            if candidate_limit is None
            else candidate_limit
        )
        self.rrf_k = settings.rrf_k if rrf_k is None else rrf_k
        if not 1 <= self.candidate_limit <= 50:
            raise ValueError("candidate_limit must be between 1 and 50")
        if self.rrf_k <= 0:
            raise ValueError("rrf_k must be positive")
        self._documents: dict[str, IngestionResult] = {}
        self._lock = RLock()

    def index_document(self, document: IngestionResult) -> None:
        with self._lock:
            self._documents[str(document.document_id)] = document
            self.bm25.index_document(document)
            if self.dense is not None:
                self.dense.index_document(document)

    def search(
        self,
        query: str,
        mode: RetrievalMode,
        top_k: int,
        principal: Principal | None = None,
    ) -> list[SearchHit]:
        with self._lock:
            if mode == "bm25":
                return self.bm25.search(query, top_k, principal)
            dense = self._get_dense()
            if mode == "dense":
                return dense.search(query, top_k, principal)

            candidate_k = max(top_k, self.candidate_limit)
            candidates = reciprocal_rank_fusion(
                [
                    self.bm25.search(query, candidate_k, principal),
                    dense.search(query, candidate_k, principal),
                ],
                top_k=candidate_k,
                rrf_k=self.rrf_k,
            )
            if not candidates:
                return []
            if self.reranker is None:
                self.reranker = self._reranker_factory()
            return self.reranker.rerank(query, candidates)[:top_k]

    def _get_dense(self) -> DenseRetriever:
        if self.dense is None:
            self.dense = self._dense_factory()
            for document in self._documents.values():
                self.dense.index_document(document)
        return self.dense

    def documents(self) -> list[IngestionResult]:
        return list(self._documents.values())
