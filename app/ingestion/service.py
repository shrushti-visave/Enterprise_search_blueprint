from pathlib import PurePosixPath

from app.ingestion.chunking import Chunker
from app.ingestion.models import (
    IngestionResult,
    SourceType,
    checksum_bytes,
    stable_document_id,
)
from app.ingestion.parsers.base import BaseParser
from app.ingestion.parsers.html import HTMLParser
from app.ingestion.parsers.markdown import MarkdownParser
from app.ingestion.parsers.pdf import PDFParser


class IngestionService:
    def __init__(self, chunker: Chunker | None = None) -> None:
        self.chunker = chunker or Chunker()
        self.parsers: dict[SourceType, BaseParser] = {
            SourceType.PDF: PDFParser(),
            SourceType.HTML: HTMLParser(),
            SourceType.MARKDOWN: MarkdownParser(),
        }
        self._by_checksum: dict[str, IngestionResult] = {}

    def ingest(self, content: bytes, filename: str) -> IngestionResult:
        checksum = checksum_bytes(content)
        existing = self._by_checksum.get(checksum)
        if existing:
            return existing.model_copy(update={"duplicated": True})

        source_type = self._source_type(filename)
        parsed = self.parsers[source_type].parse(content, filename)
        chunks = self.chunker.chunk(parsed)

        result = IngestionResult(
            document_id=stable_document_id(checksum),
            checksum=checksum,
            source_type=source_type,
            chunk_count=len(chunks),
            chunks=chunks,
        )
        self._by_checksum[checksum] = result
        return result

    @staticmethod
    def _source_type(filename: str) -> SourceType:
        extension = PurePosixPath(filename).suffix.lower()
        mapping = {
            ".pdf": SourceType.PDF,
            ".html": SourceType.HTML,
            ".htm": SourceType.HTML,
            ".md": SourceType.MARKDOWN,
            ".markdown": SourceType.MARKDOWN,
        }
        try:
            return mapping[extension]
        except KeyError:
            raise ValueError(
                "Unsupported file type; expected PDF, HTML or Markdown"
            ) from None
