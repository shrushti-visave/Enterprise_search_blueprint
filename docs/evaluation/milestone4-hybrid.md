# Milestone 4 Hybrid Smoke Evaluation

## Measured Results

This uses the same four synthetic documents and four labeled queries as the Milestone 3 smoke run. Metrics are measured output, but the sample is too small to support general quality claims.

| Retriever | Corpus | Queries | K | Recall@5 | MRR | Precision@5 | Context Precision | Context Recall | nDCG@5 | P50 | P95 | P99 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| BM25 | 4 documents | 4 | 5 | 1.00 | 1.00 | 0.20 | 0.875 | 1.00 | 1.00 | 0.071 ms | 0.086 ms | 0.086 ms |
| Dense | 4 documents | 4 | 5 | 1.00 | 1.00 | 0.20 | 0.25 | 1.00 | 1.00 | 14.216 ms | 15.632 ms | 15.632 ms |
| BM25 + dense + RRF + cross-encoder | 4 documents | 4 | 5 | 1.00 | 1.00 | 0.20 | 0.25 | 1.00 | 1.00 | 33.265 ms | 67.859 ms | 67.859 ms |

## Measurement Environment

- OS: Windows 11 Home
- CPU: 12th Gen Intel Core i7-12650H
- Python: 3.13.9
- Device: CPU
- Timing: four sequential queries after one warm-up request; model loading and index construction excluded
- P95/P99: nearest-rank estimates from four observations, so both equal the largest observed timing

## Reproduction

```powershell
python -m scripts.evaluate_retrieval --mode bm25 --top-k 5
python -m scripts.evaluate_retrieval --mode dense --top-k 5
python -m scripts.evaluate_retrieval --mode hybrid --top-k 5
```

Hybrid model versions:

- Embedder: `sentence-transformers/all-MiniLM-L6-v2`, revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`
- Reranker: `cross-encoder/ms-marco-MiniLM-L6-v2`, revision `233902d25c440f23af6f7d6e94d2946bac0bee0a`
- RRF constant: 60
- Candidate limit: 20 per retriever by default

## Interpretation and Limitations

All three modes rank the labeled document first for each smoke query, so this fixture does not distinguish ranking quality. BM25 context precision is higher because it returned fewer irrelevant candidates; dense and hybrid return four candidates from this four-document corpus. Warm latency increases from BM25 to dense and again to reranked hybrid. These timing values are local smoke measurements, not capacity or production SLO claims. There are no confidence intervals, cost measurements, semantic faithfulness scores, adversarial queries or access-control rate estimates in this fixture.

The upstream Sentence Transformers/Transformers integration emitted a `cache_dir` deprecation warning during reranker initialization. Model files were verified to cache under the workspace's `D:` drive; the warning did not prevent loading or inference.