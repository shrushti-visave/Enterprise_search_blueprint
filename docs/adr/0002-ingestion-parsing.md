# ADR 0002: Local parsing adapters with a checksum-first ingestion service

## Status

Accepted for Milestone 2.

## Context

Documents arrive in PDF, HTML and Markdown formats. The ingestion service must preserve provenance and avoid duplicate chunks.

## Decision

Use pypdf for PDF text extraction, BeautifulSoup for HTML and markdown-it-py for Markdown. Use Docling as an optional layout-aware adapter because its full OCR dependency stack is not required for the basic ingestion vertical slice.

Keep parsing behind a common interface. Use content checksums for idempotency and stable document IDs.

## Consequences

- Scanned PDFs require OCR and cannot be supported until Docling or OCR is enabled.
- The in-memory ingestion registry is temporary and will be replaced by transactional PostgreSQL persistence.
- Page/section provenance is available in the chunk model.
