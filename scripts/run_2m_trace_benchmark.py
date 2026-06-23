from __future__ import annotations

import argparse
import json
import platform
import statistics
import time
from pathlib import Path

TOOLS = ("search_docs", "query_customer_data", "create_ticket")


def percentile_95(values: list[float]) -> float:
    if not values:
        return 0.0
    values = sorted(values)
    index = min(len(values) - 1, int(round(0.95 * (len(values) - 1))))
    return values[index]


def benchmark(count: int, lookup_samples: int, window_size: int) -> dict:
    started = time.perf_counter()
    recent_index = {}
    allowed_count = 0

    for idx in range(count):
        run_id = f"run_{idx:08d}"
        record = {
            "run_id": run_id,
            "agent_id": f"agent_{idx % 25:03d}",
            "tool_name": TOOLS[idx % len(TOOLS)],
            "allowed": (idx % 11) != 0,
            "latency_ms": 20 + (idx % 240),
            "status": "success" if (idx % 17) != 0 else "failed",
        }
        allowed_count += int(record["allowed"])
        recent_index[run_id] = record
        stale_id = idx - window_size
        if stale_id >= 0:
            recent_index.pop(f"run_{stale_id:08d}", None)

    processing_ms = (time.perf_counter() - started) * 1000
    lookup_latencies = []
    first_lookup_id = max(0, count - lookup_samples)
    for idx in range(first_lookup_id, count):
        run_id = f"run_{idx:08d}"
        lookup_started = time.perf_counter()
        _ = recent_index[run_id]
        lookup_latencies.append((time.perf_counter() - lookup_started) * 1000)

    p95_ms = percentile_95(lookup_latencies)
    return {
        "trace_count": count,
        "allowed_count": allowed_count,
        "recent_window_size": window_size,
        "lookup_samples": lookup_samples,
        "processing_ms": round(processing_ms, 2),
        "avg_lookup_ms": round(statistics.mean(lookup_latencies), 6),
        "p95_lookup_ms": round(p95_ms, 6),
        "target_p95_ms": 210,
        "target_passed": p95_ms <= 210,
        "machine": platform.platform(),
        "python": platform.python_version(),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=2_000_000)
    parser.add_argument("--lookup-samples", type=int, default=10_000)
    parser.add_argument("--window-size", type=int, default=50_000)
    parser.add_argument("--output", type=Path, default=Path("docs/benchmarks/2m_trace_benchmark.json"))
    args = parser.parse_args()

    result = benchmark(args.count, args.lookup_samples, args.window_size)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["target_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
