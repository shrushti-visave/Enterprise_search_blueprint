from abc import ABC, abstractmethod
from uuid import UUID

from app.ingestion.models import ParsedDocument


class BaseParser(ABC):
    @abstractmethod
    def parse(
        self, content: bytes, filename: str, document_id: UUID
    ) -> ParsedDocument:
        raise NotImplementedError
