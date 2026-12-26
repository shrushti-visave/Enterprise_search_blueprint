from collections import OrderedDict
from pathlib import PurePosixPath
from threading import RLock

from app.ingestion.chunking import Chunker
from app.ingestion.models import (
    DocumentMetadata,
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
    def __init__(
        self,
        chunker: Chunker | None = None,
        cache_max_bytes: int = 64 * 1024 * 1024,
    ) -> None:
        if cache_max_bytes <= 0:
            raise ValueError("cache_max_bytes must be positive")
        self.chunker = chunker or Chunker()
        self.cache_max_bytes = cache_max_bytes
        self.parsers: dict[SourceType, BaseParser] = {
            SourceType.PDF: PDFParser(),
            SourceType.HTML: HTMLParser(),
            SourceType.MARKDOWN: MarkdownParser(),
        }
        self._by_identity: OrderedDict[str, tuple[IngestionResult, int]] = (
            OrderedDict()
        )
        self._cache_bytes = 0
        self._cache_lock = RLock()

    def ingest(
        self,
        content: bytes,
        filename: str,
        metadata: DocumentMetadata | None = None,
        *,
        tenant_id: str = "local",
        owner_id: str = "local-system",
        access_roles: set[str] | None = None,
        access_department: str | None = None,
    ) -> IngestionResult:
        checksum = checksum_bytes(content)
        metadata = metadata or DocumentMetadata(
            title=filename,
            department="Unassigned",
            classification="Unclassified",
        )
        source_type = self._source_type(filename)
        access_roles = access_roles or set()
        access_scope = ":".join(
            [
                tenant_id,
                owner_id,
                ",".join(sorted(access_roles)),
                access_department or "",
            ]
        )
        document_id = stable_document_id(
            checksum, metadata, source_type, access_scope
        )
        identity = str(document_id)
        with self._cache_lock:
            cached = self._by_identity.get(identity)
            if cached:
                self._by_identity.move_to_end(identity)
                return cached[0].model_copy(update={"duplicated": True})

        parsed = self.parsers[source_type].parse(
            content, filename, document_id
        )
        chunks = self.chunker.chunk(parsed)

        result = IngestionResult(
            document_id=document_id,
            checksum=checksum,
            source_type=source_type,
            metadata=metadata,
            tenant_id=tenant_id,
            owner_id=owner_id,
            access_roles=access_roles,
            access_department=access_department,
            chunk_count=len(chunks),
            chunks=chunks,
        )
        cache_size = sum(len(chunk.text.encode("utf-8")) for chunk in chunks)
        if cache_size <= self.cache_max_bytes:
            with self._cache_lock:
                while (
                    self._by_identity
                    and self._cache_bytes + cache_size > self.cache_max_bytes
                ):
                    _, (_, evicted_size) = self._by_identity.popitem(
                        last=False
                    )
                    self._cache_bytes -= evicted_size
                self._by_identity[identity] = (result, cache_size)
                self._cache_bytes += cache_size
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
