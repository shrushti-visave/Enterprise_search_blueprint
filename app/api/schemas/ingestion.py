from uuid import UUID

from pydantic import BaseModel

from app.ingestion.models import Chunk, DocumentMetadata, SourceType


class IngestionResponse(BaseModel):
    document_id: UUID
    checksum: str
    source_type: SourceType
    metadata: DocumentMetadata
    chunk_count: int
    chunks: list[Chunk]
    duplicated: bool
