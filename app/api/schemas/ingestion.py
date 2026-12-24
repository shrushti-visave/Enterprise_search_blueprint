from uuid import UUID

from pydantic import BaseModel

from app.ingestion.models import Chunk, SourceType


class IngestionResponse(BaseModel):
    document_id: UUID
    checksum: str
    source_type: SourceType
    chunk_count: int
    chunks: list[Chunk]
    duplicated: bool
