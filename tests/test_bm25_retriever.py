from uuid import uuid4

from app.ingestion.models import (
    Chunk,
    DocumentMetadata,
    IngestionResult,
    SourceType,
)
from app.retrieval.bm25 import BM25Retriever
from app.security.models import Principal


def test_bm25_prioritizes_exact_terms_and_returns_provenance() -> None:
    retriever = BM25Retriever()
    document_id = uuid4()
    document = IngestionResult(
        document_id=document_id,
        checksum="d" * 64,
        source_type=SourceType.MARKDOWN,
        metadata=DocumentMetadata(
            title="Retention Schedule",
            department="Legal",
            classification="Internal",
        ),
        chunk_count=2,
        chunks=[
            Chunk(
                id=uuid4(),
                chunk_index=0,
                text="Kubernetes deployment guide",
                text_hash="e" * 64,
                page_start=3,
                page_end=3,
                section="Deployments",
            ),
            Chunk(
                id=uuid4(),
                chunk_index=1,
                text="Records retention period is seven years",
                text_hash="f" * 64,
                page_start=None,
                page_end=None,
                section="Retention",
            ),
        ],
    )
    retriever.index_document(document)

    hits = retriever.search("retention seven years", top_k=2)

    assert hits
    assert hits[0].document_id == document_id
    assert hits[0].title == "Retention Schedule"
    assert hits[0].text == "Records retention period is seven years"
    assert hits[0].section == "Retention"


def test_bm25_returns_empty_for_no_match() -> None:
    retriever = BM25Retriever()
    retriever.index_document(
        IngestionResult(
            document_id=uuid4(),
            checksum="d" * 64,
            source_type=SourceType.MARKDOWN,
            metadata=DocumentMetadata(
                title="Network Guide",
                department="Engineering",
                classification="Internal",
            ),
            chunk_count=1,
            chunks=[
                Chunk(
                    id=uuid4(),
                    chunk_index=0,
                    text="Kubernetes deployment guide",
                    text_hash="e" * 64,
                    page_start=None,
                    page_end=None,
                    section=None,
                )
            ],
        )
    )

    assert retriever.search("unknown token", top_k=5) == []


def test_bm25_filters_cross_tenant_and_low_clearance_documents() -> None:
    retriever = BM25Retriever()
    for tenant_id, classification, suffix in [
        ("tenant-a", "Internal", "a"),
        ("tenant-a", "Restricted", "b"),
        ("tenant-b", "Internal", "c"),
    ]:
        retriever.index_document(
            IngestionResult(
                document_id=uuid4(),
                checksum=suffix * 64,
                source_type=SourceType.MARKDOWN,
                metadata=DocumentMetadata(
                    title=f"{tenant_id}-{classification}",
                    department="Engineering",
                    classification=classification,
                ),
                tenant_id=tenant_id,
                owner_id="other-user",
                access_department="Engineering",
                chunk_count=1,
                chunks=[
                    Chunk(
                        id=uuid4(),
                        chunk_index=0,
                        text="Internal access requires badge",
                        text_hash=suffix * 64,
                        page_start=None,
                        page_end=None,
                        section=None,
                    )
                ],
            )
        )

    principal = Principal(
        subject="engineering-user",
        tenant_id="tenant-a",
        department="Engineering",
        clearance="Internal",
    )
    hits = retriever.search("internal access badge", 10, principal)

    assert [hit.title for hit in hits] == ["tenant-a-Internal"]
