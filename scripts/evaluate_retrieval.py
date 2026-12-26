import argparse
import json
import math
from pathlib import Path
from time import perf_counter

from app.core.config import get_settings
from app.ingestion.models import DocumentMetadata
from app.ingestion.service import IngestionService
from app.retrieval.dense import DenseRetriever
from app.retrieval.metrics import evaluate_ranking
from app.retrieval.models import RetrievalMode
from app.retrieval.service import RetrievalService

ROOT = Path(__file__).resolve().parents[1]
GOLDEN_PATH = ROOT / "data" / "evaluation" / "milestone3_golden.json"


def run(mode: RetrievalMode, top_k: int) -> dict:
    dataset = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
    ingestion = IngestionService()
    dense = DenseRetriever() if mode in {"dense", "hybrid"} else None
    retrieval = RetrievalService(dense=dense)
    results_by_title = {}

    for item in dataset["documents"]:
        result = ingestion.ingest(
            item["text"].encode("utf-8"),
            item["filename"],
            DocumentMetadata(
                title=item["title"],
                department=item["department"],
                classification=item["classification"],
            ),
        )
        results_by_title[item["title"]] = result
        retrieval.index_document(result)

    retrieval.search(dataset["questions"][0]["query"], mode, top_k)
    query_results = []
    latencies_ms = []
    for question in dataset["questions"]:
        started = perf_counter()
        hits = retrieval.search(question["query"], mode, top_k)
        latency_ms = (perf_counter() - started) * 1000
        latencies_ms.append(latency_ms)
        relevant_chunk_ids = {
            str(chunk.id)
            for title in question["relevant_titles"]
            for chunk in results_by_title[title].chunks
        }
        metrics = evaluate_ranking(
            [str(hit.chunk_id) for hit in hits], relevant_chunk_ids, top_k
        )
        query_results.append(
            {
                "query": question["query"],
                "recall_at_k": metrics.recall_at_k,
                "mrr": metrics.mrr,
                "precision_at_k": metrics.precision_at_k,
                "ndcg_at_k": metrics.ndcg_at_k,
                "hit_rate_at_k": metrics.hit_rate_at_k,
                "context_precision": metrics.context_precision,
                "context_recall": metrics.context_recall,
                "latency_ms": round(latency_ms, 3),
                "returned_titles": [hit.title for hit in hits],
            }
        )

    count = len(query_results)
    sorted_latencies = sorted(latencies_ms)

    def percentile(value: float) -> float:
        index = max(0, math.ceil(value * count) - 1)
        return round(sorted_latencies[index], 3)

    return {
        "mode": mode,
        "top_k": top_k,
        "model": (
            get_settings().embedding_model
            if mode in {"dense", "hybrid"}
            else None
        ),
        "model_revision": (
            get_settings().embedding_model_revision
            if mode in {"dense", "hybrid"}
            else None
        ),
        "reranker_model": (
            get_settings().reranker_model if mode == "hybrid" else None
        ),
        "reranker_revision": (
            get_settings().reranker_model_revision
            if mode == "hybrid"
            else None
        ),
        "query_count": count,
        "latency_measurement": "warm request; model loading excluded",
        "p50_latency_ms": percentile(0.50),
        "p95_latency_ms": percentile(0.95),
        "p99_latency_ms": percentile(0.99),
        "mean_recall_at_k": sum(item["recall_at_k"] for item in query_results)
        / count,
        "mean_mrr": sum(item["mrr"] for item in query_results) / count,
        "mean_precision_at_k": sum(
            item["precision_at_k"] for item in query_results
        )
        / count,
        "mean_ndcg_at_k": sum(item["ndcg_at_k"] for item in query_results)
        / count,
        "mean_hit_rate_at_k": sum(
            item["hit_rate_at_k"] for item in query_results
        )
        / count,
        "mean_context_precision": sum(
            item["context_precision"] for item in query_results
        )
        / count,
        "mean_context_recall": sum(
            item["context_recall"] for item in query_results
        )
        / count,
        "per_query": query_results,
        "dataset": str(GOLDEN_PATH.relative_to(ROOT)),
        "note": "Small synthetic smoke set; not a production benchmark.",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--mode", choices=["bm25", "dense", "hybrid"], default="bm25"
    )
    parser.add_argument("--top-k", type=int, default=5)
    args = parser.parse_args()
    if args.top_k < 1:
        parser.error("--top-k must be positive")
    print(json.dumps(run(args.mode, args.top_k), indent=2))


if __name__ == "__main__":
    main()
