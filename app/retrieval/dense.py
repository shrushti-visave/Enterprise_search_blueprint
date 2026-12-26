from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np

from app.core.config import get_settings
from app.ingestion.models import IngestionResult
from app.retrieval.models import SearchHit
from app.retrieval.protocols import EmbeddingModel
from app.security.models import Principal

if TYPE_CHECKING:
    from qdrant_client import QdrantClient


class SentenceTransformerEmbeddings:
    def __init__(self) -> None:
        from sentence_transformers import SentenceTransformer

        settings = get_settings()
        cache_dir = Path(settings.embedding_cache_dir)
        cache_dir.mkdir(parents=True, exist_ok=True)
        self._model = SentenceTransformer(
            settings.embedding_model,
            revision=settings.embedding_model_revision,
            cache_folder=str(cache_dir),
        )
        get_dimension = getattr(
            self._model,
            "get_embedding_dimension",
            self._model.get_sentence_embedding_dimension,
        )
        self._dimension = get_dimension()
        if self._dimension is None:
            raise RuntimeError(
                "Embedding model did not report its vector dimension"
            )

    @property
    def dimension(self) -> int:
        return self._dimension

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        if not texts:
            return np.empty((0, self.dimension), dtype=np.float32)
        vectors = self._model.encode(
            list(texts),
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return np.asarray(vectors, dtype=np.float32)


class DenseRetriever:
    def __init__(
        self,
        collection_name: str | None = None,
        embeddings: EmbeddingModel | None = None,
        client: QdrantClient | None = None,
    ) -> None:
        from qdrant_client import QdrantClient

        settings = get_settings()
        self.collection_name = collection_name or settings.qdrant_collection
        self.embeddings = embeddings or SentenceTransformerEmbeddings()
        self.client = client or QdrantClient(":memory:")
        self._documents: dict[str, IngestionResult] = {}
        self._collection_ready = False

    def index_document(self, document: IngestionResult) -> None:
        from qdrant_client import models

        if not document.chunks:
            self._documents[str(document.document_id)] = document
            return

        if not self._collection_ready:
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=models.VectorParams(
                    size=self.embeddings.dimension,
                    distance=models.Distance.COSINE,
                ),
            )
            self._collection_ready = True

        vectors = self.embeddings.encode(
            [chunk.text for chunk in document.chunks]
        )
        points = [
            models.PointStruct(
                id=str(chunk.id),
                vector=vector.tolist(),
                payload={
                    "document_id": str(document.document_id),
                    "title": document.metadata.title,
                    "department": document.metadata.department,
                    "classification": document.metadata.classification,
                    "tenant_id": document.tenant_id,
                    "owner_id": document.owner_id,
                    "access_roles": sorted(document.access_roles),
                    "access_department": document.access_department,
                    "classification_rank": self._classification_rank(
                        document.metadata.classification
                    ),
                    "text": chunk.text,
                    "page_start": chunk.page_start,
                    "page_end": chunk.page_end,
                    "section": chunk.section,
                },
            )
            for chunk, vector in zip(document.chunks, vectors, strict=True)
        ]
        self.client.upsert(collection_name=self.collection_name, points=points)
        self._documents[str(document.document_id)] = document

    def search(
        self,
        query: str,
        top_k: int,
        principal: Principal | None = None,
    ) -> list[SearchHit]:
        if not self._collection_ready:
            return []
        vector = self.embeddings.encode([query])[0].tolist()
        query_filter = (
            self._build_access_filter(principal) if principal else None
        )
        response = self.client.query_points(
            collection_name=self.collection_name,
            query=vector,
            limit=top_k,
            with_payload=True,
            query_filter=query_filter,
        )
        return [
            SearchHit(
                chunk_id=point.id,
                document_id=point.payload["document_id"],
                title=point.payload["title"],
                department=point.payload["department"],
                classification=point.payload["classification"],
                text=point.payload["text"],
                page_start=point.payload.get("page_start"),
                page_end=point.payload.get("page_end"),
                section=point.payload.get("section"),
                score=float(point.score),
            )
            for point in response.points
        ]

    @staticmethod
    def _classification_rank(classification: str) -> int:
        from app.security.models import CLASSIFICATION_RANK

        return CLASSIFICATION_RANK.get(classification.casefold(), -1)

    @staticmethod
    def _build_access_filter(principal: Principal):
        from qdrant_client import models

        access_conditions = [
            models.FieldCondition(
                key="owner_id",
                match=models.MatchValue(value=principal.subject),
            )
        ]
        if principal.roles:
            access_conditions.append(
                models.FieldCondition(
                    key="access_roles",
                    match=models.MatchAny(any=sorted(principal.roles)),
                )
            )
        if principal.department:
            access_conditions.append(
                models.FieldCondition(
                    key="access_department",
                    match=models.MatchValue(value=principal.department),
                )
            )
        return models.Filter(
            must=[
                models.FieldCondition(
                    key="tenant_id",
                    match=models.MatchValue(value=principal.tenant_id),
                ),
                models.FieldCondition(
                    key="classification_rank",
                    range=models.Range(lte=principal.clearance_rank),
                ),
                models.Filter(should=access_conditions),
            ]
        )
