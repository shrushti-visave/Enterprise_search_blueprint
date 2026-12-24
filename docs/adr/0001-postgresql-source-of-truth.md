# ADR 0001: PostgreSQL is the canonical state store

## Status

Accepted for Milestone 1.

## Context

Documents, ACLs, ingestion state and evaluation labels require transactions and durable relationships. Qdrant and sparse-search indexes are derived retrieval indexes.

## Decision

Use PostgreSQL for canonical metadata and source state. Use Alembic for schema migrations. Keep Qdrant out of Milestone 1.

## Consequences

- Document and ACL updates are transactional.
- Search indexes can be rebuilt from canonical state.
- Database readiness is a meaningful deployment gate.
- PostgreSQL FTS remains a later retrieval option.
