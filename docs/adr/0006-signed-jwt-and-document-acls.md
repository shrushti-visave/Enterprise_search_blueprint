# ADR 0006: Signed identity claims and document-level ACL evaluation

## Status

Accepted for Milestone 6.

## Decision

Require HS256-signed JWTs for ingestion, search and answer routes. Derive subject, tenant, roles, department and clearance only from verified claims. Require an expiry and tenant/subject claims. Enforce tenant, owner, role, department and classification policy before candidates reach API results.

## Consequences

- `JWT_SECRET` must be injected through a secret manager or environment; no default signing key exists.
- This project does not issue tokens or integrate with an enterprise identity provider. A production deployment must connect the verifier to the organization’s issuer/key rotation policy.
- ACL filtering is applied to local BM25 and Qdrant retrieval; Postgres RLS and durable ACL synchronization are not yet exercised without a running PostgreSQL instance.
