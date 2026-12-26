from uuid import UUID

from app.ingestion.chunking import Chunker
from app.ingestion.models import ParsedBlock, ParsedDocument, SourceType


def test_chunker_overlap_and_stable_hashes() -> None:
    parsed = ParsedDocument(
        source_type=SourceType.MARKDOWN,
        filename="test.md",
        checksum="a" * 64,
        document_id=UUID("9f0a2b86-cc10-4d86-b0f4-4a66fae6c6d3"),
        blocks=[
            ParsedBlock(
                text="alpha beta gamma delta epsilon zeta", section="Policy"
            )
        ],
    )

    chunks = Chunker(max_chars=18, overlap_chars=6).chunk(parsed)

    assert len(chunks) >= 2
    assert chunks[0].text_hash != chunks[-1].text_hash
    assert chunks[0].section == "Policy"
    assert all(chunk.text.strip() for chunk in chunks)
    assert all(len(chunk.text) <= 18 for chunk in chunks)
    assert (
        chunks[0].id
        == Chunker(max_chars=18, overlap_chars=6).chunk(parsed)[0].id
    )
    assert any(
        left.text[-6:] == right.text[:6]
        for left, right in zip(chunks, chunks[1:], strict=False)
    )


def test_chunker_rejects_invalid_overlap() -> None:
    try:
        Chunker(max_chars=10, overlap_chars=10)
    except ValueError:
        return

    raise AssertionError("Invalid overlap should fail")


def test_chunker_skips_blank_blocks() -> None:
    parsed = ParsedDocument(
        source_type=SourceType.MARKDOWN,
        filename="empty.md",
        checksum="b" * 64,
        document_id=UUID("9f0a2b86-cc10-4d86-b0f4-4a66fae6c6d3"),
        blocks=[ParsedBlock(text=" \n ")],
    )

    assert Chunker().chunk(parsed) == []
