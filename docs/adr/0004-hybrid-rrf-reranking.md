# ADR 0004: Reciprocal Rank Fusion followed by cross-encoder reranking

## Status

Accepted for Milestone 4.

## Context

BM25 and dense retrievers emit incomparable raw scores. Hybrid search must combine their candidate rankings and improve top-result ordering without applying an expensive cross-encoder to the full corpus.

## Decision

Retrieve at most 20 candidates per retriever by default, fuse ranks with Reciprocal Rank Fusion using `k=60`, and rerank only the fused candidate set with `cross-encoder/ms-marco-MiniLM-L6-v2` at a pinned model revision. Candidate count is configurable up to 50. Keep raw RRF score and cross-encoder score in separate response fields.

## Consequences

- The cross-encoder adds CPU latency and is only loaded when hybrid mode is first requested.
- Warm smoke measurements show increasing latency from BM25 to dense to reranked hybrid; the four-query set is too small to establish production performance.
- The compact MS MARCO model is a baseline; domain relevance and latency need measurement on a larger labeled corpus.
- Local Qdrant and in-memory BM25 remain process-local and are not production storage.
- This path still has no ACL filters and must remain local-only until authorization is implemented.