from uuid import UUID

from markdown_it import MarkdownIt

from app.ingestion.models import (
    ParsedBlock,
    ParsedDocument,
    SourceType,
    checksum_bytes,
)
from app.ingestion.parsers.base import BaseParser


class MarkdownParser(BaseParser):
    def parse(
        self, content: bytes, filename: str, document_id: UUID
    ) -> ParsedDocument:
        text = content.decode("utf-8", errors="replace")
        tokens = MarkdownIt("commonmark").parse(text)
        blocks: list[ParsedBlock] = []
        section: str | None = None

        for index, token in enumerate(tokens):
            if token.type != "inline":
                continue

            text = token.content.strip()
            if not text:
                continue

            if index >= 1 and tokens[index - 1].type == "heading_open":
                section = text
                continue

            blocks.append(ParsedBlock(text=text, section=section))

        if not blocks:
            raise ValueError("Markdown contains no usable text")

        return ParsedDocument(
            source_type=SourceType.MARKDOWN,
            filename=filename,
            checksum=checksum_bytes(content),
            document_id=document_id,
            blocks=blocks,
        )
