from collections.abc import Sequence
from typing import Protocol

import numpy as np

from app.ingestion.models import IngestionResult
from app.retrieval.models import SearchHit


class EmbeddingModel(Protocol):
    @property
    def dimension(self) -> int: ...

    def encode(self, texts: Sequence[str]) -> np.ndarray: ...


class Retriever(Protocol):
    def index_document(self, document: IngestionResult) -> None: ...

    def search(self, query: str, top_k: int) -> list[SearchHit]: ...


class Reranker(Protocol):
    def rerank(
        self, query: str, candidates: Sequence[SearchHit]
    ) -> list[SearchHit]: ...
