# Model Card

## Embeddings

- Model: `sentence-transformers/all-MiniLM-L6-v2`
- Revision: `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`
- Use: local dense retrieval embeddings, normalized and indexed with cosine distance
- Known tradeoff: compact/fast baseline; must be evaluated against domain-specific BGE/E5 encoders
- Runtime: CPU supported; first run downloads weights to configured cache

## Reranker

- Model: `cross-encoder/ms-marco-MiniLM-L6-v2`
- Revision: `233902d25c440f23af6f7d6e94d2946bac0bee0a`
- Use: rerank at most 50 fused candidates; default candidate limit 20
- Known tradeoff: adds CPU latency; MS MARCO relevance may not match enterprise/legal/finance domains

## Answer Model

- Provider/model: configurable OpenAI-compatible chat-completions API, default model label `gpt-4o-mini`
- No provider result is claimed as measured without `LLM_API_KEY` and a successful run.
- Generation is evidence-conditioned; structural citation validation is deterministic, semantic claim support is not guaranteed.

## Limitations

The included four-query synthetic fixture is not a representative benchmark. Do not use the reported scores to claim production quality. No fine-tuning or model training occurs in this repository.
