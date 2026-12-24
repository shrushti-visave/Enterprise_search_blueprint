# Enterprise Search 2.0

A production-minded, permission-aware enterprise knowledge search platform.

## Milestone 1: Foundation

Milestone 1 establishes the repository, FastAPI service, PostgreSQL database, structured configuration and canonical data schema. Retrieval, ingestion and authentication are intentionally deferred.

## Architecture

```mermaid
flowchart LR
    Client[Client] --> API[FastAPI]
    API --> Live[/live]
    API --> Ready[/ready]
    Ready --> DB[(PostgreSQL)]
    API --> Logs[Structured JSON Logs]
```

## Quick Start

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
Copy-Item .env.example .env
docker compose up --build
```

Open:

- API docs: http://localhost:8000/docs
- Liveness: http://localhost:8000/live
- Readiness: http://localhost:8000/ready

## Database Migration

```powershell
alembic upgrade head
```

## Tests

```powershell
pytest -q
ruff check app tests
```

## Milestone 2: Ingestion and Chunking

The ingestion API accepts PDF, HTML and Markdown uploads:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/v1/documents/ingest" `
  -Method Post `
  -Form @{ file = Get-Item ".\data\manifest\sample.md" }
```

Implemented guarantees:

- SHA-256 content checksums
- Stable document and chunk identifiers
- Idempotent checksum-based ingestion
- Page provenance for PDFs
- Section provenance for HTML and Markdown
- Configurable chunk size and overlap
- 50 MB upload limit

Docling remains an optional layout-aware parser extra:

```powershell
pip install -e ".[docling]"
```

## Current Scope

- FastAPI application and Pydantic configuration
- PostgreSQL connection with SQLAlchemy async sessions
- Canonical tenant, identity, document, ACL and evaluation schema
- Alembic migrations
- Docker Compose deployment
- Liveness and database readiness endpoints
