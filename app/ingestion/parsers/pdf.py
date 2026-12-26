from io import BytesIO
from uuid import UUID

from pypdf import PdfReader

from app.ingestion.models import (
    ParsedBlock,
    ParsedDocument,
    SourceType,
    checksum_bytes,
)
from app.ingestion.parsers.base import BaseParser


class PDFParser(BaseParser):
    def parse(
        self, content: bytes, filename: str, document_id: UUID
    ) -> ParsedDocument:
        reader = PdfReader(BytesIO(content))
        blocks: list[ParsedBlock] = []

        for page_number, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if text:
                blocks.append(
                    ParsedBlock(
                        text=text,
                        page_start=page_number,
                        page_end=page_number,
                    )
                )

        if not blocks:
            raise ValueError("PDF contains no extractable text")

        return ParsedDocument(
            source_type=SourceType.PDF,
            filename=filename,
            checksum=checksum_bytes(content),
            document_id=document_id,
            blocks=blocks,
        )
