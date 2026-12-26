# Milestone 3 Retrieval Baseline

## Scope

These are measured results from the included synthetic smoke fixture, not a production benchmark. The fixture contains four documents and four human-labeled queries. Each query has one relevant document. Metrics use relevant chunk IDs derived from those labels.

## Results

| Retriever | Corpus | Queries | K | Mean Recall@5 | Mean MRR |
|---|---:|---:|---:|---:|---:|
| BM25 (`rank-bm25`) | 4 documents | 4 | 5 | 1.00 | 1.00 |
| Dense (Qdrant local) | 4 documents | 4 | 5 | 1.00 | 1.00 |

## Reproduction

```powershell
python -m scripts.evaluate_retrieval --mode bm25 --top-k 5
python -m scripts.evaluate_retrieval --mode dense --top-k 5
```

Dense model: `sentence-transformers/all-MiniLM-L6-v2`, revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`, vectors normalized and searched with cosine similarity. The local model weights are cached under `.cache/huggingface`.

## Interpretation and Limitations

The perfect scores are expected on a tiny hand-authored smoke fixture and do not establish comparative quality. The corpus is too small to make meaningful claims about generalization, statistical uncertainty, latency, throughput or cost. Dense retrieval returned all four corpus chunks for each query because `top_k` was five; the relevant chunk ranked first in each case.

Use a fixed 100-150 query set with train/dev/test separation before publishing quality claims. ACL filtering is not implemented, indexes are in process memory, and this service must remain local-only until authorization and durable storage are added.
