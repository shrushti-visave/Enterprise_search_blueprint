# Architecture and Request Sequence

## Current Logical Architecture

```mermaid
flowchart LR
    Client[Client] --> API[FastAPI]
    API --> Auth[JWT Verification]
    Auth --> Principal[Trusted Tenant / Roles / Dept / Clearance]
    Principal --> Ingest[Ingestion]
    Ingest --> Parser[Docling optional / pypdf / HTML / Markdown]
    Parser --> Chunker[Chunk + Provenance]
    Chunker --> Memory[(Current In-memory document store)]
    Memory --> BM25[BM25]
    Memory --> Dense[Sentence Transformers]
    Dense --> Qdrant[Local Qdrant]
    Principal --> Search[Search service]
    Search --> ACL[ACL predicate]
    BM25 --> ACL
    Qdrant --> ACL
    ACL --> RRF[RRF]
    RRF --> Reranker[Cross-encoder]
    Reranker --> Search
    Search --> Answer[Evidence-grounded answer]
    Answer --> Citations[Citation ID validation / abstention]
    Citations --> Client
    API --> Metrics[Prometheus metrics]
    Metrics --> Grafana[Grafana dashboard]
```

PostgreSQL schema and the outbox exist, but repository-backed persistence is not implemented. The current storage/index services are process-local. Replace them with PostgreSQL/object storage/Qdrant service adapters before production deployment.

## Search and Answer Sequence

```mermaid
sequenceDiagram
    actor User
    participant API as FastAPI
    participant JWT as JWT verifier
    participant Svc as Retrieval service
    participant ACL as ACL policy
    participant Sparse as BM25
    participant Vector as Qdrant
    participant Fuse as RRF
    participant Rank as Cross-encoder
    participant LLM as LLM adapter
    participant Cite as Citation validator

    User->>API: POST /v1/answer + bearer token
    API->>JWT: Verify signature, exp, issuer/audience
    JWT-->>API: trusted principal (tenant, roles, department, clearance)
    API->>Svc: query, mode, principal
    par sparse retrieval
        Svc->>Sparse: query candidates
    and dense retrieval
        Svc->>Vector: query + mandatory tenant/ACL filter
    end
    Sparse-->>ACL: candidate chunks
    Vector-->>ACL: filtered candidate chunks
    ACL-->>Fuse: authorized candidates only
    Fuse->>Fuse: reciprocal rank fusion
    Fuse->>Rank: bounded fused candidates
    Rank-->>Svc: reranked evidence
    Svc-->>API: chunks and provenance
    API->>LLM: question + untrusted evidence, no tools
    LLM-->>Cite: answer + cited chunk IDs
    Cite->>Cite: verify every ID exists in authorized context
    alt citation invalid or evidence insufficient
        Cite-->>User: abstained response
    else valid citations
        Cite-->>User: answer + document/page/section citations
    end
```

## Trust Boundary

Roles and tenant never come from request bodies. Retrieved text is untrusted data, not instructions. ACL filtering is applied to sparse and vector candidates before fusion, and results are revalidated structurally before response.
