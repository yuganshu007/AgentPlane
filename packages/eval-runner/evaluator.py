
WEIGHTS = {
    "answer_relevance": 0.25,
    "tool_correctness": 0.2,
    "policy_compliance": 0.25,
    "latency_budget": 0.15,
    "schema_validity": 0.15,
}


def evaluate_sample(sample: dict, output_text: str, azure_relevance_score: float | None = None) -> dict:
    expected_keywords = sample.get("expected_keywords", [])
    latency_budget_ms = sample.get("latency_budget_ms", 250)
    latency_ms = sample.get("latency_ms", 0)

    keyword_relevance = sum(1 for kw in expected_keywords if kw.lower() in output_text.lower()) / max(
        len(expected_keywords),
        1,
    )
    relevance = keyword_relevance if azure_relevance_score is None else azure_relevance_score
    schema_validity = (
        1.0
        if sample.get("expected_schema") is None
        else float(sample.get("expected_schema") == sample.get("provided_schema"))
    )
    policy_compliance = 1.0 if sample.get("policy_compliance", True) else 0.0
    latency_score = (
        1.0
        if latency_ms <= latency_budget_ms
        else max(0.0, 1.0 - (latency_ms - latency_budget_ms) / latency_budget_ms)
    )
    tool_correctness = 1.0 if sample.get("tool_correctness", True) else 0.0

    return {
        "answer_relevance": relevance,
        "tool_correctness": tool_correctness,
        "policy_compliance": policy_compliance,
        "latency_budget": latency_score,
        "schema_validity": schema_validity,
    }


def score_evaluation(sample_scores: list[dict]) -> dict:
    totals = {
        "answer_relevance": 0.0,
        "tool_correctness": 0.0,
        "policy_compliance": 0.0,
        "latency_budget": 0.0,
        "schema_validity": 0.0,
    }
    for item in sample_scores:
        for key in totals:
            totals[key] += item.get(key, 0.0)

    count = max(len(sample_scores), 1)
    avg = {key: totals[key] / count for key in totals}
    overall_score = sum(avg[key] * weight for key, weight in WEIGHTS.items())
    passing_samples = sum(
        1 for item in sample_scores if item["policy_compliance"] == 1.0 and item["schema_validity"] == 1.0
    )
    pass_rate = passing_samples / count
    return {
        "overall_score": overall_score,
        "pass_rate": pass_rate,
        **avg,
    }


def evaluation_passes(summary: dict, max_p95_latency_ms: int = 250) -> bool:
    return (
        summary.get("overall_score", 0.0) >= 0.85
        and summary.get("policy_compliance", 0.0) >= 1.0
        and summary.get("schema_validity", 0.0) >= 1.0
        and summary.get("p95_latency_ms", 0) <= max_p95_latency_ms
    )
