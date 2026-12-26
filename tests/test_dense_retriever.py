from uuid import UUID, uuid4

import numpy as np

from app.ingestion.models import (
    Chunk,
    DocumentMetadata,
    IngestionResult,
    SourceType,
)
from app.retrieval.dense import DenseRetriever
from app.security.models import Principal


class FakeEmbedder:
    dimension = 2

    def encode(self, texts: list[str]) -> np.ndarray:
        vectors = {"policy retention": [1.0, 0.0], "weather": [0.0, 1.0]}
        return np.asarray([vectors[text] for text in texts], dtype=np.float32)


class FakeEmbeddings:
    dimension = 2

    def __init__(self) -> None:
        self.model = FakeEmbedder()

    def encode(self, texts: list[str]) -> np.ndarray:
        return self.model.encode(texts)


def test_dense_retriever_returns_nearest_chunk() -> None:
    retriever = DenseRetriever(
        collection_name="test_dense",
        embeddings=FakeEmbeddings(),
    )
    doc_id = uuid4()
    metadata = DocumentMetadata(
        title="Retention", department="Legal", classification="Internal"
    )
    chunks = [
        Chunk(
            id=UUID("f83e30c2-65bb-4eb0-8862-b74ec8ec4ea9"),
            chunk_index=0,
            text="policy retention",
            text_hash="a" * 64,
            page_start=1,
            page_end=1,
            section="Records",
        ),
        Chunk(
            id=UUID("ae2e07c8-8db7-411f-b8e3-adb49a7b42a8"),
            chunk_index=1,
            text="weather",
            text_hash="b" * 64,
            page_start=None,
            page_end=None,
            section=None,
        ),
    ]
    retriever.index_document(
        IngestionResult(
            document_id=doc_id,
            checksum="c" * 64,
            source_type=SourceType.MARKDOWN,
            metadata=metadata,
            tenant_id="tenant-a",
            owner_id="owner-a",
            access_department="Legal",
            access_roles={"legal"},
            chunk_count=2,
            chunks=chunks,
        )
    )

    hits = retriever.search("policy retention", top_k=1)

    assert len(hits) == 1
    assert hits[0].chunk_id == chunks[0].id
    assert hits[0].document_id == doc_id
    assert hits[0].score == 1.0

    authorized = retriever.search(
        "policy retention",
        top_k=1,
        principal=Principal(
            subject="user-b",
            tenant_id="tenant-a",
            roles={"legal"},
            clearance="Internal",
        ),
    )
    cross_tenant = retriever.search(
        "policy retention",
        top_k=1,
        principal=Principal(
            subject="owner-a",
            tenant_id="tenant-b",
            clearance="Restricted",
        ),
    )
    low_clearance = retriever.search(
        "policy retention",
        top_k=1,
        principal=Principal(
            subject="user-b",
            tenant_id="tenant-a",
            roles={"legal"},
            clearance="Public",
        ),
    )

    assert authorized[0].document_id == doc_id
    assert cross_tenant == []
    assert low_clearance == []
