from __future__ import annotations

import argparse
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "apps" / "api-python"))

from db import get_session, init_db  # noqa: E402
from models import SyntheticTrace  # noqa: E402
from sqlmodel import select  # noqa: E402


def benchmark_trace_lookup(samples: int) -> dict[str, float]:
    init_db()
    latencies = []
    with get_session() as session:
        for idx in range(samples):
            run_id = f"run_{idx:08d}"
            started = time.perf_counter()
            session.exec(select(SyntheticTrace).where(SyntheticTrace.run_id == run_id)).first()
            latencies.append((time.perf_counter() - started) * 1000)
    p95 = statistics.quantiles(latencies, n=100)[94] if len(latencies) >= 100 else max(latencies, default=0)
    return {"samples": samples, "p95_ms": round(p95, 2), "avg_ms": round(statistics.mean(latencies), 2)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=int, default=500)
    args = parser.parse_args()
    result = benchmark_trace_lookup(args.samples)
    print(f"p95 trace query latency: {result['p95_ms']} ms")
    print(f"average trace query latency: {result['avg_ms']} ms")


if __name__ == "__main__":
    main()
