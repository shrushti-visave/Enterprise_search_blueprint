from uuid import uuid4

from app.ingestion.models import DocumentMetadata, IngestionResult, SourceType
from app.security.acl import can_read_document
from app.security.models import Principal


def make_document() -> IngestionResult:
    return IngestionResult(
        document_id=uuid4(),
        checksum="d" * 64,
        source_type=SourceType.MARKDOWN,
        metadata=DocumentMetadata(
            title="Legal policy",
            department="Legal",
            classification="Confidential",
        ),
        chunk_count=0,
        chunks=[],
        tenant_id="tenant-a",
        owner_id="alice",
        access_roles={"legal"},
        access_department="Legal",
    )


def test_acl_allows_owner_role_and_department_with_clearance() -> None:
    document = make_document()
    assert can_read_document(
        Principal(
            subject="alice", tenant_id="tenant-a", clearance="Confidential"
        ),
        document,
    )
    assert can_read_document(
        Principal(
            subject="bob",
            tenant_id="tenant-a",
            roles={"legal"},
            clearance="Confidential",
        ),
        document,
    )
    assert can_read_document(
        Principal(
            subject="carol",
            tenant_id="tenant-a",
            department="Legal",
            clearance="Restricted",
        ),
        document,
    )


def test_acl_denies_cross_tenant_wrong_role_and_low_clearance() -> None:
    document = make_document()
    assert not can_read_document(
        Principal(
            subject="bob",
            tenant_id="tenant-b",
            roles={"legal"},
            clearance="Restricted",
        ),
        document,
    )
    assert not can_read_document(
        Principal(
            subject="bob",
            tenant_id="tenant-a",
            roles={"engineering"},
            clearance="Restricted",
        ),
        document,
    )
    assert not can_read_document(
        Principal(
            subject="bob",
            tenant_id="tenant-a",
            roles={"legal"},
            clearance="Internal",
        ),
        document,
    )


def test_unknown_classification_fails_closed() -> None:
    document = make_document().model_copy(
        update={
            "metadata": DocumentMetadata(
                title="Mystery",
                department="Legal",
                classification="TopSecret",
            )
        }
    )
    principal = Principal(
        subject="alice", tenant_id="tenant-a", clearance="Restricted"
    )

    assert not can_read_document(principal, document)
