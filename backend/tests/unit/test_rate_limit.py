from app.core.rate_limit import FixedWindowLimiter


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def test_allows_up_to_the_limit_then_says_when_to_retry() -> None:
    clock = Clock()
    limiter = FixedWindowLimiter(limit=2, window_seconds=60, clock=clock)

    assert limiter.hit("a") is None
    assert limiter.hit("a") is None
    clock.now += 15
    assert limiter.hit("a") == 45


def test_keys_are_counted_separately() -> None:
    limiter = FixedWindowLimiter(limit=1, window_seconds=60, clock=Clock())

    assert limiter.hit("a") is None
    assert limiter.hit("b") is None
    assert limiter.hit("a") is not None


def test_a_new_window_starts_fresh() -> None:
    clock = Clock()
    limiter = FixedWindowLimiter(limit=1, window_seconds=60, clock=clock)
    limiter.hit("a")

    clock.now += 60

    assert limiter.hit("a") is None
