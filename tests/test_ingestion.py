from io import BytesIO
from uuid import UUID

from pypdf import PdfWriter

from app.ingestion.models import DocumentMetadata
from app.ingestion.parsers.pdf import PDFParser
from app.ingestion.service import IngestionService


def test_markdown_ingestion_is_idempotent() -> None:
    service = IngestionService()
    content = b"# Retention\n\nRecords are retained for seven years.\n"

    first = service.ingest(content, "retention.md")
    second = service.ingest(content, "retention.md")

    assert first.document_id == second.document_id
    assert first.checksum == second.checksum
    assert second.duplicated is True
    assert second.chunk_count == first.chunk_count


def test_same_content_with_different_metadata_is_not_deduplicated() -> None:
    service = IngestionService()
    content = b"Same policy content."

    engineering = service.ingest(
        content,
        "policy.md",
        DocumentMetadata(
            title="Policy",
            department="Engineering",
            classification="Internal",
        ),
    )
    legal = service.ingest(
        content,
        "policy.md",
        DocumentMetadata(
            title="Policy",
            department="Legal",
            classification="Confidential",
        ),
    )

    assert engineering.checksum == legal.checksum
    assert engineering.document_id != legal.document_id
    assert engineering.chunks[0].id != legal.chunks[0].id


def test_same_content_with_different_parser_type_is_not_deduplicated() -> None:
    service = IngestionService()
    content = b"<p>Policy text.</p>\n\nPlain policy."

    html_result = service.ingest(content, "policy.html")
    markdown_result = service.ingest(content, "policy.md")

    assert html_result.checksum == markdown_result.checksum
    assert html_result.document_id != markdown_result.document_id
    assert html_result.source_type.value == "html"
    assert markdown_result.source_type.value == "markdown"


def test_ingestion_cache_is_bounded() -> None:
    service = IngestionService(cache_max_bytes=8)
    first = service.ingest(b"12345678", "one.md")
    second = service.ingest(b"abcdefgh", "two.md")

    assert first.duplicated is False
    assert second.duplicated is False
    assert service._cache_bytes <= service.cache_max_bytes
    assert len(service._by_identity) == 1


def test_html_ingestion_preserves_section() -> None:
    service = IngestionService()
    content = b"<h2>Security</h2><p>Use MFA for privileged access.</p>"

    result = service.ingest(content, "policy.html")

    assert result.chunk_count == 1
    assert result.chunks[0].section == "Security"
    assert "MFA" in result.chunks[0].text


def test_pdf_parser_rejects_document_without_extractable_text() -> None:
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    output = BytesIO()
    writer.write(output)

    try:
        PDFParser().parse(output.getvalue(), "blank.pdf", UUID(int=1))
    except ValueError:
        return

    raise AssertionError("A PDF without extractable text should fail")


def test_unsupported_extension_is_rejected() -> None:
    try:
        IngestionService().ingest(b"hello", "document.txt")
    except ValueError:
        return

    raise AssertionError("Unsupported extension should fail")
