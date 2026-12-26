from hashlib import sha256
from uuid import NAMESPACE_URL, uuid5

from app.ingestion.models import Chunk, ParsedDocument


class Chunker:
    def __init__(
        self, max_chars: int = 1000, overlap_chars: int = 100
    ) -> None:
        if max_chars <= 0:
            raise ValueError("max_chars must be positive")
        if overlap_chars < 0 or overlap_chars >= max_chars:
            raise ValueError(
                "overlap_chars must be non-negative and below max_chars"
            )
        self.max_chars = max_chars
        self.overlap_chars = overlap_chars

    def chunk(self, parsed: ParsedDocument) -> list[Chunk]:
        pieces: list[Chunk] = []

        for block in parsed.blocks:
            if not block.text.strip():
                continue
            for text_piece in self._split_text(block.text):
                text_hash = sha256(text_piece.encode("utf-8")).hexdigest()
                chunk_id = uuid5(
                    NAMESPACE_URL,
                    "enterprise-search-chunk:"
                    f"{parsed.document_id}:{text_hash}:{len(pieces)}",
                )
                pieces.append(
                    Chunk(
                        id=chunk_id,
                        chunk_index=len(pieces),
                        text=text_piece,
                        text_hash=text_hash,
                        page_start=block.page_start,
                        page_end=block.page_end,
                        section=block.section,
                    )
                )

        return pieces

    def _split_text(self, text: str) -> list[str]:
        normalized = " ".join(text.split())
        if len(normalized) <= self.max_chars:
            return [normalized]

        pieces: list[str] = []
        start = 0

        while start < len(normalized):
            end = min(start + self.max_chars, len(normalized))
            if end < len(normalized):
                boundary = normalized.rfind(" ", start + 1, end)
                if boundary > start:
                    end = boundary

            piece = normalized[start:end].strip()
            if piece:
                pieces.append(piece)

            if end >= len(normalized):
                break

            start = max(start + 1, end - self.overlap_chars)

        return pieces
