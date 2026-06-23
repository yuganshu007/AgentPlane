from __future__ import annotations

from run_2m_trace_benchmark import benchmark


def test_trace_benchmark_enforces_p95_budget_on_sample_window() -> None:
    result = benchmark(count=20_000, lookup_samples=1_000, window_size=5_000)
    assert result["trace_count"] == 20_000
    assert result["target_passed"] is True
    assert result["p95_lookup_ms"] <= result["target_p95_ms"]
