import time
from collections.abc import Iterator
from contextlib import contextmanager


@contextmanager
def track_latency(metric_name: str, storage: dict) -> Iterator[None]:
    start = time.perf_counter()
    try:
        yield
    finally:
        end = time.perf_counter()
        storage[metric_name] = int((end - start) * 1000)
