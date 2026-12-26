from uuid import UUID

from bs4 import BeautifulSoup

from app.ingestion.models import (
    ParsedBlock,
    ParsedDocument,
    SourceType,
    checksum_bytes,
)
from app.ingestion.parsers.base import BaseParser


class HTMLParser(BaseParser):
    def parse(
        self, content: bytes, filename: str, document_id: UUID
    ) -> ParsedDocument:
        html = content.decode("utf-8", errors="replace")
        soup = BeautifulSoup(html, "html.parser")

        for element in soup(["script", "style", "nav", "footer"]):
            element.decompose()

        blocks: list[ParsedBlock] = []
        section: str | None = None

        for element in soup.find_all(["h1", "h2", "h3", "h4", "p", "li"]):
            text = " ".join(element.get_text(" ", strip=True).split())
            if not text:
                continue

            if element.name.startswith("h"):
                section = text
            else:
                blocks.append(ParsedBlock(text=text, section=section))

        if not blocks:
            raise ValueError("HTML contains no usable text")

        return ParsedDocument(
            source_type=SourceType.HTML,
            filename=filename,
            checksum=checksum_bytes(content),
            document_id=document_id,
            blocks=blocks,
        )
