from __future__ import annotations

import asyncio
import logging
import random
import time
from typing import TYPE_CHECKING, Any

import httpx

from ._errors import BlockDbError, RateLimitError
from ._telemetry import ActivityEvent, RequestActivity

if TYPE_CHECKING:
    from ._config import ClientConfig, RetryPolicy
    from ._ratelimit import RateLimiter
    from .auth import TokenProvider

logger = logging.getLogger("blockdb")


class AsyncTransport:
    """Low-level async HTTP transport layer.

    Responsibilities:
    - Attach Bearer tokens to every request via :class:`~blockdb.auth.TokenProvider`.
    - Serialise request bodies as JSON.
    - Deserialise response bodies and raise structured errors.
    - Retry transient failures with configurable exponential back-off.
    - Fire optional logging hooks from :class:`~blockdb._config.ClientConfig`.

    Callers should use :meth:`post`.  All other methods are internal.
    """

    def __init__(
        self,
        config: "ClientConfig",
        token_provider: "TokenProvider",
        http_client: httpx.AsyncClient | None = None,
        rate_limiter: "RateLimiter | None" = None,
    ) -> None:
        self._config = config
        self._token_provider = token_provider
        self._rate_limiter = rate_limiter
        self._owns_client = http_client is None
        self._http = http_client or httpx.AsyncClient(
            timeout=httpx.Timeout(
                timeout=config.timeout,
                connect=config.connect_timeout,
            ),
        )

    # ---------------------------------------------------------------------- #
    # Public interface
    # ---------------------------------------------------------------------- #

    async def post(
        self,
        path: str,
        body: dict[str, Any],
        *,
        extra_headers: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Execute a POST request and return the parsed JSON body.

        Automatically handles token attachment, error parsing, and retries.
        """
        url = f"{self._config.base_url}{path}"
        return await self._execute_with_retry(url, body, extra_headers or {})

    async def aclose(self) -> None:
        """Release the underlying HTTP client if we own it."""
        if self._owns_client:
            await self._http.aclose()

    # ---------------------------------------------------------------------- #
    # Retry logic
    # ---------------------------------------------------------------------- #

    async def _execute_with_retry(
        self,
        url: str,
        body: dict[str, Any],
        extra_headers: dict[str, str],
    ) -> dict[str, Any]:
        policy = self._config.retry_policy
        # Strip base_url prefix for the path used in activity events.
        path = url[len(self._config.base_url):]
        chain_id: int | None = body.get("chain_id")
        last_exc: Exception | None = None

        for attempt in range(policy.max_retries + 1):
            self._fire(RequestActivity(
                event=ActivityEvent.REQUEST_START,
                operation="blockdb.evm.post",
                path=path,
                chain_id=chain_id,
                attempt=attempt,
                http_status=None,
                elapsed_ms=None,
                error=None,
            ))
            t0 = time.monotonic()
            try:
                result = await self._execute_once(url, body, extra_headers)
                elapsed = (time.monotonic() - t0) * 1000
                self._fire(RequestActivity(
                    event=ActivityEvent.REQUEST_END,
                    operation="blockdb.evm.post",
                    path=path,
                    chain_id=chain_id,
                    attempt=attempt,
                    http_status=200,
                    elapsed_ms=elapsed,
                    error=None,
                ))
                return result
            except RateLimitError as exc:
                elapsed = (time.monotonic() - t0) * 1000
                # 429 is always retriable; prefer server-supplied wait time.
                if attempt >= policy.max_retries:
                    last_exc = exc
                    self._fire(RequestActivity(
                        event=ActivityEvent.REQUEST_END,
                        operation="blockdb.evm.post",
                        path=path,
                        chain_id=chain_id,
                        attempt=attempt,
                        http_status=exc.http_status,
                        elapsed_ms=elapsed,
                        error=exc,
                    ))
                    break
                delay = exc.retry_after_seconds or self._backoff(attempt, policy)
                self._fire(RequestActivity(
                    event=ActivityEvent.RETRY,
                    operation="blockdb.evm.post",
                    path=path,
                    chain_id=chain_id,
                    attempt=attempt,
                    http_status=exc.http_status,
                    elapsed_ms=elapsed,
                    error=exc,
                ))
                logger.warning(
                    "Rate limited by BlockDB API; retrying in %.1fs (attempt %d/%d)",
                    delay,
                    attempt + 1,
                    policy.max_retries,
                )
                await asyncio.sleep(delay)
            except BlockDbError as exc:
                elapsed = (time.monotonic() - t0) * 1000
                http_status = exc.http_status or 0
                is_retryable = (
                    http_status in policy.retryable_status_codes
                    or exc.retryable
                )
                if not is_retryable or attempt >= policy.max_retries:
                    self._fire(RequestActivity(
                        event=ActivityEvent.REQUEST_END,
                        operation="blockdb.evm.post",
                        path=path,
                        chain_id=chain_id,
                        attempt=attempt,
                        http_status=exc.http_status,
                        elapsed_ms=elapsed,
                        error=exc,
                    ))
                    raise
                last_exc = exc
                delay = self._backoff(attempt, policy)
                self._fire(RequestActivity(
                    event=ActivityEvent.RETRY,
                    operation="blockdb.evm.post",
                    path=path,
                    chain_id=chain_id,
                    attempt=attempt,
                    http_status=exc.http_status,
                    elapsed_ms=elapsed,
                    error=exc,
                ))
                logger.warning(
                    "Retryable error %s (HTTP %s); retrying in %.1fs (attempt %d/%d)",
                    exc.code,
                    http_status,
                    delay,
                    attempt + 1,
                    policy.max_retries,
                )
                await asyncio.sleep(delay)

        assert last_exc is not None
        raise last_exc

    def _fire(self, activity: RequestActivity) -> None:
        """Call the on_activity hook if configured, swallowing hook exceptions."""
        hook = self._config.on_activity
        if hook is None:
            return
        try:
            hook(activity)
        except Exception:
            logger.debug("on_activity hook raised an exception; ignoring", exc_info=True)

    async def _execute_once(
        self,
        url: str,
        body: dict[str, Any],
        extra_headers: dict[str, str],
    ) -> dict[str, Any]:
        if self._rate_limiter is not None:
            await self._rate_limiter.acquire()

        token = await self._token_provider.get_token()
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            **extra_headers,
        }

        if self._config.on_request:
            self._config.on_request("POST", url, body)

        try:
            response = await self._http.post(url, json=body, headers=headers)
        except httpx.RequestError as exc:
            raise BlockDbError(f"Network error: {exc}") from exc

        payload: dict[str, Any] = {}
        try:
            payload = response.json()
        except (ValueError, httpx.DecodingError):
            payload = {"raw": response.text}

        if self._config.on_response:
            self._config.on_response(response.status_code, url, payload)

        if response.status_code == 401:
            # Token may have been revoked mid-flight; invalidate cache.
            await self._token_provider.invalidate()
            raise BlockDbError._from_payload(payload, response.status_code)

        if response.status_code >= 400:
            raise BlockDbError._from_payload(payload, response.status_code)

        return payload

    # ---------------------------------------------------------------------- #
    # Backoff calculation
    # ---------------------------------------------------------------------- #

    @staticmethod
    def _backoff(attempt: int, policy: "RetryPolicy") -> float:
        if policy.retry_delays:
            idx = min(attempt, len(policy.retry_delays) - 1)
            return policy.retry_delays[idx]
        delay = min(policy.base_delay * (2**attempt), policy.max_delay)
        if policy.jitter:
            delay *= random.uniform(0.5, 1.0)
        return delay
