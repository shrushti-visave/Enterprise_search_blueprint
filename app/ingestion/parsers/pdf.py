from io import BytesIO

from pypdf import PdfReader

from app.ingestion.models import (
    ParsedBlock,
    ParsedDocument,
    SourceType,
    checksum_bytes,
)
from app.ingestion.parsers.base import BaseParser


class PDFParser(BaseParser):
    def parse(self, content: bytes, filename: str) -> ParsedDocument:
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
            blocks=blocks,
        )
