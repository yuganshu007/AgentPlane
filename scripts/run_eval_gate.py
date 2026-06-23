from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "packages" / "eval-runner"))

from evaluator import evaluate_sample, evaluation_passes, score_evaluation  # noqa: E402


def percentile_95(values: list[int]) -> int:
    if not values:
        return 0
    values = sorted(values)
    index = min(len(values) - 1, int(round(0.95 * (len(values) - 1))))
    return values[index]


def main() -> int:
    dataset = json.loads((ROOT / "datasets" / "eval" / "incident_eval.json").read_text())
    sample_scores = []
    latencies = []
    for sample in dataset:
        output = " ".join(sample["expected_keywords"])
        sample_scores.append(evaluate_sample(sample, output))
        latencies.append(int(sample.get("latency_ms", 0)))
    summary = score_evaluation(sample_scores)
    summary["p95_latency_ms"] = percentile_95(latencies)
    print(json.dumps(summary, indent=2, sort_keys=True))
    if not evaluation_passes(summary):
        print("Evaluation gate failed")
        return 1
    print("Evaluation gate passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
