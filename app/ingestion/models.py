from enum import StrEnum
from hashlib import sha256
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import BaseModel, ConfigDict, Field


class SourceType(StrEnum):
    PDF = "pdf"
    HTML = "html"
    MARKDOWN = "markdown"


class DocumentMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=1024)
    department: str = Field(min_length=1, max_length=255)
    classification: str = Field(min_length=1, max_length=255)
    source_uri: str | None = Field(default=None, max_length=2048)


class ParsedBlock(BaseModel):
    text: str
    page_start: int | None = None
    page_end: int | None = None
    section: str | None = None


class ParsedDocument(BaseModel):
    source_type: SourceType
    filename: str
    checksum: str
    document_id: UUID
    blocks: list[ParsedBlock]


class Chunk(BaseModel):
    id: UUID
    chunk_index: int
    text: str
    text_hash: str
    page_start: int | None
    page_end: int | None
    section: str | None


class IngestionResult(BaseModel):
    document_id: UUID
    checksum: str
    source_type: SourceType
    metadata: DocumentMetadata
    tenant_id: str = "local"
    owner_id: str = "local-system"
    access_roles: set[str] = Field(default_factory=set)
    access_department: str | None = None
    chunk_count: int
    chunks: list[Chunk]
    duplicated: bool = False


def checksum_bytes(content: bytes) -> str:
    return sha256(content).hexdigest()


def stable_document_id(
    checksum: str,
    metadata: DocumentMetadata,
    source_type: SourceType,
    access_scope: str = "local",
) -> UUID:
    metadata_hash = sha256(
        metadata.model_dump_json().encode("utf-8")
    ).hexdigest()
    return uuid5(
        NAMESPACE_URL,
        "enterprise-search-document:"
        f"{source_type}:{checksum}:{metadata_hash}:{access_scope}",
    )
