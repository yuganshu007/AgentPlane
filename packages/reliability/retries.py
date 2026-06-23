from __future__ import annotations

import random
import time
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


class RetryExhaustedError(RuntimeError):
    pass


def retry_call(
    operation: Callable[[], T],
    *,
    attempts: int = 3,
    base_delay_ms: int = 50,
    jitter_ms: int = 10,
    retry_on: tuple[type[Exception], ...] = (Exception,),
) -> T:
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            return operation()
        except retry_on as exc:
            last_error = exc
            if attempt == attempts:
                break
            delay = (base_delay_ms * (2 ** (attempt - 1)) + random.randint(0, jitter_ms)) / 1000
            time.sleep(delay)
    raise RetryExhaustedError(f"operation failed after {attempts} attempts") from last_error
