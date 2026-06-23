from __future__ import annotations

from tracing import track_latency


def test_track_latency_records_metric() -> None:
    storage = {}
    with track_latency("policy_ms", storage):
        sum(range(100))
    assert "policy_ms" in storage
    assert storage["policy_ms"] >= 0
