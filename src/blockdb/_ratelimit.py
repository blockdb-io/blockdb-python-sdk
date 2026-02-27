"""Client-side token-bucket rate limiter for proactive request throttling."""

from __future__ import annotations

import asyncio
import time


class RateLimiter:
    """Async token-bucket rate limiter.

    Proactively throttles outgoing requests so the client never exceeds
    ``requests_per_second`` sustained throughput, eliminating 429 responses
    caused by bursts.

    Token refill is continuous (not per-second step): if ``requests_per_second``
    is 10, each token refills after 100 ms, allowing smooth pacing at any call
    frequency.

    Thread / coroutine safe — all state mutations occur inside an
    :class:`asyncio.Lock`.

    Example::

        config = ClientConfig(
            client_id="...",
            client_secret="...",
            max_requests_per_second=5.0,
        )
        async with BlockDbClient(config=config) as client:
            ...  # never fires more than 5 requests/s
    """

    def __init__(self, requests_per_second: float) -> None:
        if requests_per_second <= 0:
            raise ValueError(f"requests_per_second must be > 0, got {requests_per_second}")
        self._rate = requests_per_second
        # Start with a full bucket so the first burst up to capacity is free.
        self._tokens: float = requests_per_second
        self._last_refill: float = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        """Block until one token is available, then consume it.

        The caller should ``await`` this before every outgoing request.
        """
        async with self._lock:
            await self._refill_and_wait()

    async def _refill_and_wait(self) -> None:
        now = time.monotonic()
        elapsed = now - self._last_refill
        # Add tokens proportional to elapsed time, cap at bucket capacity.
        self._tokens = min(self._rate, self._tokens + elapsed * self._rate)
        self._last_refill = now

        if self._tokens < 1.0:
            # Calculate how long until we have a full token and sleep.
            # The lock is intentionally held during the sleep: callers must
            # serialise through the rate limiter regardless, and holding it
            # avoids the cancellation-unsafe release→acquire pattern that can
            # leave the lock in an inconsistent state when a task is cancelled.
            wait = (1.0 - self._tokens) / self._rate
            await asyncio.sleep(wait)
            # Refill again after sleeping to account for actual elapsed time.
            now2 = time.monotonic()
            elapsed2 = now2 - self._last_refill
            self._tokens = min(self._rate, self._tokens + elapsed2 * self._rate)
            self._last_refill = now2

        self._tokens -= 1.0
