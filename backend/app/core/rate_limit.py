"""A small in-memory rate limiter for the extraction endpoint (ADR 0009).

Counts are kept per process and lost on restart. That is enough for one server; several
servers would need a shared store such as Redis or Postgres.
"""

import math
import threading
import time
from collections.abc import Callable


class FixedWindowLimiter:
    """Allow `limit` hits per key in each window of `window_seconds`."""

    def __init__(
        self, limit: int, window_seconds: int, clock: Callable[[], float] = time.monotonic
    ) -> None:
        self.limit = limit
        self.window_seconds = window_seconds
        self._clock = clock
        self._lock = threading.Lock()  # FastAPI runs sync routes in a thread pool
        self._windows: dict[str, tuple[float, int]] = {}  # key -> (window start, hits)

    def hit(self, key: str) -> int | None:
        """Count a hit. Returns None if allowed, or the seconds until the window resets."""
        now = self._clock()
        with self._lock:
            start, hits = self._windows.get(key, (now, 0))
            if now - start >= self.window_seconds:
                start, hits = now, 0
            if hits >= self.limit:
                return max(1, math.ceil(start + self.window_seconds - now))
            self._windows[key] = (start, hits + 1)
            # Drop finished windows so memory does not grow with every visitor.
            if len(self._windows) > 10_000:
                cutoff = now - self.window_seconds
                self._windows = {k: v for k, v in self._windows.items() if v[0] > cutoff}
            return None
