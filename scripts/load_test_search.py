import argparse
import asyncio
import json
import math
from time import perf_counter

import httpx


async def run(
    base_url: str, token: str, query: str, mode: str, count: int
) -> dict:
    latencies: list[float] = []
    failures = 0
    semaphore = asyncio.Semaphore(20)
    headers = {"Authorization": f"Bearer {token}"}
    body = {"query": query, "mode": mode, "top_k": 10}

    async with httpx.AsyncClient(timeout=30.0) as client:

        async def send_one() -> None:
            nonlocal failures
            async with semaphore:
                started = perf_counter()
                try:
                    response = await client.post(
                        f"{base_url.rstrip('/')}/v1/search",
                        headers=headers,
                        json=body,
                    )
                    if response.status_code != 200:
                        failures += 1
                    else:
                        latencies.append((perf_counter() - started) * 1000)
                except httpx.HTTPError:
                    failures += 1

        await asyncio.gather(*(send_one() for _ in range(count)))

    ordered = sorted(latencies)
    if not ordered:
        return {"requests": count, "successes": 0, "failures": failures}

    def percentile(q: float) -> float:
        return round(ordered[max(0, math.ceil(q * len(ordered)) - 1)], 3)

    return {
        "requests": count,
        "successes": len(latencies),
        "failures": failures,
        "concurrency_limit": 20,
        "p50_ms": percentile(0.50),
        "p95_ms": percentile(0.95),
        "p99_ms": percentile(0.99),
        "note": (
            "Client-side local load test; run only against a "
            "controlled deployment."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--query", required=True)
    parser.add_argument(
        "--mode", choices=["bm25", "dense", "hybrid"], default="hybrid"
    )
    parser.add_argument("--count", type=int, default=100)
    parser.add_argument("--token", required=True)
    args = parser.parse_args()
    if not 1 <= args.count <= 10000:
        parser.error("--count must be between 1 and 10000")
    print(
        json.dumps(
            asyncio.run(
                run(args.url, args.token, args.query, args.mode, args.count)
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
