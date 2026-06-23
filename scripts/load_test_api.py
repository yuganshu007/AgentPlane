from __future__ import annotations

import argparse
import statistics
import time

import httpx


def percentile_95(values: list[float]) -> float:
    if not values:
        return 0.0
    values = sorted(values)
    index = min(len(values) - 1, int(round(0.95 * (len(values) - 1))))
    return values[index]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--requests", type=int, default=100)
    parser.add_argument("--p95-budget-ms", type=float, default=250)
    args = parser.parse_args()

    latencies = []
    for _ in range(args.requests):
        started = time.perf_counter()
        response = httpx.get(f"{args.base_url}/health", timeout=5)
        response.raise_for_status()
        latencies.append((time.perf_counter() - started) * 1000)

    p95_ms = percentile_95(latencies)
    print(f"requests={args.requests} avg_ms={statistics.mean(latencies):.2f} p95_ms={p95_ms:.2f}")
    return 0 if p95_ms <= args.p95_budget_ms else 1


if __name__ == "__main__":
    raise SystemExit(main())
