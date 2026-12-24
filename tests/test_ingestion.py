from io import BytesIO

from pypdf import PdfWriter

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
        PDFParser().parse(output.getvalue(), "blank.pdf")
    except ValueError:
        return

    raise AssertionError("A PDF without extractable text should fail")


def test_unsupported_extension_is_rejected() -> None:
    try:
        IngestionService().ingest(b"hello", "document.txt")
    except ValueError:
        return

    raise AssertionError("Unsupported extension should fail")
