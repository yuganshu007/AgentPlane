from __future__ import annotations

from evaluator import evaluate_sample, evaluation_passes, score_evaluation


def test_evaluation_scores_expected_keywords_and_gate_passes() -> None:
    scores = [
        evaluate_sample(
            {
                "expected_keywords": ["root cause", "latency"],
                "latency_ms": 120,
                "policy_compliance": True,
                "tool_correctness": True,
            },
            "root cause was latency",
        )
    ]
    summary = score_evaluation(scores)
    summary["p95_latency_ms"] = 120
    assert summary["overall_score"] >= 0.85
    assert evaluation_passes(summary) is True
