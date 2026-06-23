from __future__ import annotations

import pytest
from retries import RetryExhaustedError, retry_call


def test_retry_call_recovers_after_transient_failure() -> None:
    calls = {"count": 0}

    def flaky() -> str:
        calls["count"] += 1
        if calls["count"] < 2:
            raise ValueError("transient")
        return "ok"

    assert retry_call(flaky, attempts=3, base_delay_ms=0, jitter_ms=0, retry_on=(ValueError,)) == "ok"
    assert calls["count"] == 2


def test_retry_call_raises_after_exhaustion() -> None:
    with pytest.raises(RetryExhaustedError):
        retry_call(lambda: (_ for _ in ()).throw(ValueError("bad")), attempts=2, base_delay_ms=0, jitter_ms=0)
