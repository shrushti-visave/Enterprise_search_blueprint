# Enterprise Search 2.0

A production-minded, permission-aware enterprise knowledge search platform.

## Architecture

```mermaid
flowchart LR
  Client[Local Client] --> API[FastAPI]
  API --> Ingest[Ingestion]
  Ingest --> Parse[PDF / HTML / Markdown]
  Parse --> Chunks[Chunks with Provenance]
  Chunks --> BM25[BM25 Index]
  Chunks --> Dense[Sentence Transformers]
  Dense --> Qdrant[In-memory Qdrant]
  Client --> Search[POST /v1/search]
  Search --> BM25
  Search --> Qdrant
  BM25 --> RRF[Reciprocal Rank Fusion]
  Qdrant --> RRF
  RRF --> Rerank[Cross-Encoder Reranker]
  Rerank --> Search
  API --> Logs[Structured JSON Logs]
```

## Quick Start

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev,retrieval]"
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"
# Put the printed value in .env as JWT_SECRET=...
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Docker and PostgreSQL are not required for the local demo. Ingestion and
retrieval indexes are in process memory and reset when the API restarts. Dense
model weights cache under `.cache/huggingface` on the workspace drive.

After putting the generated key in `.env`, mint a short-lived local token in
another PowerShell window:

```powershell
$token = python -m scripts.dev_token --subject alice --tenant demo --department Engineering --clearance Restricted --role Engineering
```

Open:

- API docs: http://localhost:8000/docs
- Liveness: http://localhost:8000/live
- Readiness: http://localhost:8000/ready

## Tests and CI

```powershell
pytest -q
ruff check app alembic tests scripts
ruff format --check app alembic tests scripts
```

## Milestone 3: Search

Ingest a file with metadata:

```powershell
curl.exe -F "file=@README.md;type=text/markdown" `
  -F "title=Sample policy" `
  -F "department=Engineering" `
  -F "classification=Internal" `
  -H "Authorization: Bearer $token" `
  http://127.0.0.1:8000/v1/documents/ingest
```

Search using BM25:

```powershell
curl.exe -X POST http://127.0.0.1:8000/v1/search `
  -H "Content-Type: application/json" `
  -H "Authorization: Bearer $token" `
  -d '{"query":"deployment rollback","mode":"bm25","top_k":5}'
```

Use `"mode":"dense"` for vector search, or `"mode":"hybrid"` for BM25+dense
candidate retrieval, RRF fusion, and cross-encoder reranking. First use of dense
or hybrid mode downloads the pinned models.

Run the reproducible smoke evaluation:

```powershell
python -m scripts.evaluate_retrieval --mode bm25 --top-k 5
python -m scripts.evaluate_retrieval --mode dense --top-k 5
python -m scripts.evaluate_retrieval --mode hybrid --top-k 5
```

For a grounded answer, use `POST /v1/answer` with a bearer token. Set
`LLM_API_KEY` in the environment to enable the OpenAI-compatible provider; with
no key configured, the endpoint fails closed with HTTP 503. Prometheus metrics
are exposed at `/metrics`, and a Grafana dashboard definition is in
`observability/grafana/enterprise-search-dashboard.json`.

The included four-query synthetic fixture is for smoke testing only. It is not
representative of the blueprint's 100-150 query evaluation set.
Measured smoke-set output and limitations are recorded in
[docs/evaluation/milestone3-baseline.md](docs/evaluation/milestone3-baseline.md).
Milestone 4 results are in
[docs/evaluation/milestone4-hybrid.md](docs/evaluation/milestone4-hybrid.md).

Optional OpenTelemetry tracing can be installed and enabled with
`OTEL_ENABLED=true`; set `OTEL_EXPORTER_OTLP_ENDPOINT` to a trusted collector.
Tracing is disabled by default. CI runs tests/lint/migration SQL generation;
the release workflow publishes a container to GHCR on branch/tag pushes.

## Milestone 4: Hybrid and Reranking

Hybrid mode takes up to 20 results from BM25 and dense retrieval, combines ranks
using Reciprocal Rank Fusion ($k=60$), then cross-encoder reranks the fused
candidate set. The API returns `rrf_score`, `rerank_score`, and the final
`score` separately. Candidate count is configurable from 1 to 50.

For each chunk, RRF adds `1 / (k + rank)` from each retriever where it appears;
this fuses ranks without comparing BM25 and cosine scores directly.

The encoder is `sentence-transformers/all-MiniLM-L6-v2` and the reranker is
`cross-encoder/ms-marco-MiniLM-L6-v2`; both revisions are pinned in settings.

## Milestone 2: Ingestion and Chunking

The ingestion API accepts PDF, HTML and Markdown uploads:

```powershell
curl.exe -F "file=@README.md;type=text/markdown" `
  -F "title=Sample policy" `
  -F "department=Engineering" `
  -F "classification=Internal" `
  -H "Authorization: Bearer $token" `
  http://127.0.0.1:8000/v1/documents/ingest
```

Implemented guarantees:

- SHA-256 content checksums
- Stable document and chunk identifiers
- Idempotent checksum-based ingestion
- Page provenance for PDFs
- Section provenance for HTML and Markdown
- Configurable chunk size and overlap
- 50 MB upload limit
- Explicit uploader-supplied title, department and classification metadata

This ingestion endpoint is a local-development vertical slice. It requires a
verified JWT and assigns owner/role/department ACL scope from the signed claims,
but stores data and indexes in process memory. Do not use it for confidential
documents or expose it beyond localhost until persistent storage and production
identity integration are complete.

Docling can be installed as an optional dependency, but its parser adapter is
not implemented yet:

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
- BM25 and dense search with a shared API contract
- Hybrid RRF retrieval and cross-encoder reranking
- In-memory Qdrant baseline and deterministic retrieval metrics
- Synthetic four-question evaluation fixture
- JWT principal validation and tenant/department/role/classification ACL filters
- Evidence-grounded answer API with citation-ID validation and abstention
- Prometheus metrics and GitHub Actions CI
- GHCR publish workflow and optional local Grafana/Prometheus profile
- Deterministic Recall/Precision/MRR/nDCG/HitRate and context precision/recall metrics
- Citation precision/recall utilities
- Bounded concurrent search load-test client

Run the load-test harness only against a controlled local service:

```powershell
python -m scripts.load_test_search --token $token --query "retention policy" --mode hybrid --count 100
```

## Remaining Production Gates

This is not yet a production deployment. PostgreSQL schema exists, but
repository-backed document/index persistence, durable ingestion jobs, update /
delete convergence, PostgreSQL RLS, production OIDC/JWKS key rotation, TLS,
secret-manager integration, load testing and a representative 100-150 query
evaluation are still outstanding. The provider has not been evaluated against a
live API key. Live Docker/PostgreSQL checks were not run in this storage-limited
environment.

Security and design artifacts: [API contracts](docs/api.md),
[threat model](docs/threat-model.md), [model card](docs/model-card.md),
[data card](docs/data-card.md), [architecture/sequence diagrams](docs/architecture.md),
[operations runbook](docs/runbook.md), and ADRs in [docs/adr](docs/adr).
