from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

TOOLS = ["search_docs", "query_customer_data", "create_ticket"]
REASONS = ["allowed", "role denied", "missing required argument"]


def generate(count: int, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    frame = pd.DataFrame(
        {
            "run_id": [f"run_{idx:08d}" for idx in range(count)],
            "agent_id": [f"agent_{idx % 25:03d}" for idx in range(count)],
            "tool_name": [TOOLS[idx % len(TOOLS)] for idx in range(count)],
            "allowed": [(idx % 11) != 0 for idx in range(count)],
            "policy_reason": [REASONS[0 if (idx % 11) != 0 else idx % len(REASONS)] for idx in range(count)],
            "latency_ms": [20 + (idx % 240) for idx in range(count)],
            "status": ["success" if (idx % 17) != 0 else "failed" for idx in range(count)],
            "timestamp": pd.date_range("2026-01-01", periods=count, freq="s"),
            "token_count": [100 + (idx % 1200) for idx in range(count)],
            "error_type": [None if (idx % 17) != 0 else "tool_timeout" for idx in range(count)],
        }
    )
    frame.to_parquet(output, index=False)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=2_000_000)
    parser.add_argument("--output", type=Path, default=Path("datasets/synthetic_tool_traces/traces.parquet"))
    args = parser.parse_args()
    generate(args.count, args.output)
    print(f"Generated {args.count:,} synthetic tool traces at {args.output}")


if __name__ == "__main__":
    main()
