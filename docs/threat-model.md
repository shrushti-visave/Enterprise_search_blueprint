# Security Threat Model

## Scope

Current service surfaces: multipart document ingestion, BM25/dense/hybrid search, answer generation, citation validation, JWT authentication, local Qdrant, PostgreSQL schema and Prometheus metrics.

## Assets

- Tenant and principal identity claims
- Uploaded documents and extracted chunks
- ACL metadata, citations and answer contents
- Provider credentials and signed-token key
- Operational traces and quality measurements

## Trust Boundaries

- Client to FastAPI: untrusted request fields and files
- JWT issuer to API: verified signed claims only
- Document content to prompt: untrusted data, never instructions
- API to LLM provider: external network and provider processing
- API to search indexes: derived data; ACL predicates must be applied at every retrieval path

## Threats and Controls

| Threat | Control | Status |
|---|---|---|
| Caller forges tenant or roles in request | Identity claims only from HS256 JWT; request schemas do not accept principals | Implemented; live issuer/key rotation not integrated |
| Cross-tenant or cross-role retrieval | Tenant, owner/role/department and classification filtering in BM25 and Qdrant before output | Unit-tested; PostgreSQL/RLS not yet live |
| Forged/expired token | Explicit HS256 allowlist, required exp/sub/tenant claims, optional issuer/audience checks | Unit-tested |
| Unknown classification leaks data | Unknown labels map to deny | Unit-tested |
| Prompt injection in documents | Evidence is framed as untrusted; no tools exposed; answer citations constrained to retrieved chunk IDs | Basic control; adversarial prompt evaluation incomplete |
| Citation fabrication | Citations must map to retrieved chunk IDs; otherwise abstain | Unit-tested structurally; claim-to-evidence semantics not proven |
| Oversized upload | 50 MiB API read bound | Implemented |
| Secrets in logs/repository | JWT/LLM values are SecretStr/env-only; logs do not include queries or text | Implemented baseline; deployment secret manager not wired |
| Model/API outage | Bounded request timeout and generic 503 | Partial; retry/circuit breaker deferred |
| Cache cross-scope leakage | Current retrieval cache is process-local; ACL filter is applied before hits | Cache is not a response cache |
| Resource exhaustion | Upload and top-k bounds, bounded ingestion cache, rerank candidate cap | Partial; load tests required |

## Residual Risks

- HS256 is suitable for the local demo only. Production should use OIDC/JWKS asymmetric validation, key rotation and issuer-owned claim mapping.
- In-memory document/retrieval state is lost on restart and does not provide transactional ACL updates.
- No TLS, production secret manager, retention automation or database row-level security has been exercised.
- Metrics endpoint should remain on a trusted network; it exposes aggregate operations only.
- Provider requests contain retrieved evidence; confirm contractual retention/privacy terms before use.

## Security Test Matrix

`tests/test_auth.py`, `tests/test_security_acl.py`, `tests/test_bm25_retriever.py`, `tests/test_dense_retriever.py`, and `tests/test_search_api.py` cover missing/invalid/expired tokens, tenant/role/department/clearance decisions, retrieval isolation and protected route behavior. Live adversarial and load tests remain outstanding.
