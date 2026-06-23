from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "apps" / "api-python"))

from db import get_session, init_db  # noqa: E402
from models import SyntheticTrace  # noqa: E402


def load(input_path: Path, batch_size: int) -> int:
    init_db()
    count = 0
    frame = pd.read_parquet(input_path)
    with get_session() as session:
        for start in range(0, len(frame), batch_size):
            rows = frame.iloc[start : start + batch_size].to_dict(orient="records")
            for row in rows:
                session.add(SyntheticTrace(**row))
            session.commit()
            count += len(rows)
    return count


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=Path("datasets/synthetic_tool_traces/traces.parquet"))
    parser.add_argument("--batch-size", type=int, default=5000)
    args = parser.parse_args()
    os.environ.setdefault("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/agentplane")
    count = load(args.input, args.batch_size)
    print(f"Loaded {count:,} synthetic traces")


if __name__ == "__main__":
    main()
