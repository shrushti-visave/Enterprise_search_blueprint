from abc import ABC, abstractmethod

from app.ingestion.models import ParsedDocument


class BaseParser(ABC):
    @abstractmethod
    def parse(self, content: bytes, filename: str) -> ParsedDocument:
        raise NotImplementedError
