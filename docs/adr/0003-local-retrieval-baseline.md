# ADR 0003: Local retrieval baseline with BM25 and in-memory Qdrant

## Status

Accepted for Milestone 3.

## Context

Search needs a keyword baseline and a dense baseline that work without Docker or PostgreSQL on the development machine.

## Decision

Use rank-bm25 for transparent BM25 scoring, Sentence Transformers with a pinned all-MiniLM-L6-v2 revision for local embeddings, and Qdrant's in-memory client for vector search. Hide both implementations behind a RetrievalService so the storage backend can later move to PostgreSQL/Qdrant services.

## Consequences

- This mode is process-local and loses the index on restart.
- It is suitable for experiments, not production deployment.
- all-MiniLM-L6-v2 is compact and fast, but should be benchmarked against stronger BGE/E5 encoders.
- Dense model weights are downloaded separately and should be cached outside the nearly full C: drive.
- ACL filtering is not implemented yet; search must remain local-only until the authorization milestone.
