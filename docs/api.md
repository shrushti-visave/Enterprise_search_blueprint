# API Contracts

The OpenAPI document is served at `/openapi.json`; interactive docs are at `/docs`.

## Authentication

`POST /v1/documents/ingest`, `POST /v1/search`, and `POST /v1/answer` require `Authorization: Bearer <JWT>`. The server validates HS256 signature, expiry, issuer/audience when configured, and requires `sub` and `tenant_id`. Request JSON/form fields cannot override identity claims.

JWT claims consumed by the API:

```json
{
  "sub": "user-123",
  "tenant_id": "tenant-1",
  "roles": ["legal"],
  "department": "Legal",
  "clearance": "Confidential",
  "exp": 1893456000
}
```

## Search

`POST /v1/search` accepts `query`, `mode` (`bm25`, `dense`, `hybrid`) and bounded `top_k`. Results include document/chunk identifiers, provenance and separate RRF/reranker scores where applicable. Authorization is enforced before candidates are returned.

## Answers

`POST /v1/answer` accepts the same query/mode/top-k shape. It returns `answer`, validated `citations`, `abstained`, `trace_id` and `retrieval_mode`. Citation IDs must refer to evidence retrieved for that request; invalid or missing citations cause abstention.

## Ingestion

`POST /v1/documents/ingest` accepts multipart file plus title, department, classification and optional source URI. Tenant and owner come from the verified JWT. Initial ACL is owner plus the authenticated roles and department; clients cannot submit arbitrary principal IDs.

## Operational endpoints

- `GET /live`: process liveness.
- `GET /ready`: PostgreSQL connection readiness.
- `GET /metrics`: Prometheus metrics; labels exclude query text, content and user identifiers.

Current indexes and document storage are process-local. PostgreSQL schema exists, but repository-backed persistence is not yet implemented.
