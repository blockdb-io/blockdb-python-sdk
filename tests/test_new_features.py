"""Unit tests for the new production-hardening features:
- DeserializationError
- RateLimiter (token bucket)
- RetryPolicy.retry_delays (explicit delay list)
- RequestActivity / on_activity hook
"""

from __future__ import annotations

import asyncio
import time
from unittest.mock import MagicMock

import httpx
import pytest
import respx

from blockdb import (
    ActivityEvent,
    BlockDbClient,
    ClientConfig,
    DeserializationError,
    RequestActivity,
)
from blockdb._config import RetryPolicy
from blockdb._errors import ServerError
from blockdb._ratelimit import RateLimiter
from blockdb._transport import AsyncTransport
from blockdb.auth._provider import TokenProvider, _CachedToken
from blockdb.evm.primitives._models import Block


TOKEN_URL = "https://user.blockdb.io/api/authorization/token"
API_BASE = "https://api.blockdb.io/v1"

TOKEN_RESPONSE = {
    "access_token": "test-token",
    "refresh_token": "test-refresh",
    "expires_in": 900,
}

BLOCK_DATA = {
    "block_number": 21_000_000,
    "block_hash": "0xabc",
    "parent_block_hash": "0xdef",
    "receipt_root": "0x123",
    "miner": "0xminer",
    "gas_limit": 30_000_000,
    "extra_data": "0x",
    "size": 1234,
    "timestamp_utc": "2024-01-01T00:00:00Z",
    "_tracing_id": "trace-1",
}

BLOCKS_RESPONSE = {
    "meta": {"chain_id": 1, "request_window": {}},
    "data": [BLOCK_DATA],
    "cursor": None,
    "count": 1,
}


def _make_transport(max_retries: int = 0, base_delay: float = 0.0, retry_delays=None):
    cfg = ClientConfig(
        client_id="cid",
        client_secret="csec",
        retry_policy=RetryPolicy(
            max_retries=max_retries,
            base_delay=base_delay,
            jitter=False,
            retry_delays=retry_delays,
        ),
    )
    http = httpx.AsyncClient()
    provider = TokenProvider(cfg, http)
    provider._cached = _CachedToken(
        access_token="valid-token",
        refresh_token=None,
        expires_at=time.monotonic() + 900,
    )
    transport = AsyncTransport(cfg, provider, http)
    return transport, http, cfg


# ============================================================================
# DeserializationError
# ============================================================================


def test_deserialization_error_on_missing_required_field() -> None:
    """Block.from_dict raises DeserializationError when a required field is absent."""
    incomplete = {
        "block_hash": "0xabc",
        # block_number and other required fields missing
    }
    with pytest.raises(DeserializationError) as exc_info:
        Block.from_dict(incomplete)

    err = exc_info.value
    assert "Block" in err.message
    assert "received_keys" in err.details


def test_deserialization_error_is_blockdb_error() -> None:
    from blockdb import BlockDbError
    with pytest.raises(BlockDbError):
        Block.from_dict({})


def test_deserialization_ok_with_full_data() -> None:
    """from_dict succeeds when all required fields are present."""
    block = Block.from_dict(BLOCK_DATA)
    assert block.block_number == 21_000_000
    assert block.block_hash == "0xabc"


# ============================================================================
# RateLimiter — token bucket
# ============================================================================


@pytest.mark.asyncio
async def test_rate_limiter_allows_initial_burst() -> None:
    """First request goes through immediately (bucket starts full)."""
    limiter = RateLimiter(10.0)
    t0 = time.monotonic()
    await limiter.acquire()
    elapsed = time.monotonic() - t0
    assert elapsed < 0.05  # essentially instant


@pytest.mark.asyncio
async def test_rate_limiter_throttles_excess_requests() -> None:
    """Requests beyond the burst are delayed by approximately 1/rate seconds."""
    limiter = RateLimiter(5.0)  # 1 token per 200 ms
    # Drain the bucket (5 tokens available at start)
    for _ in range(5):
        await limiter.acquire()
    # Next acquire must wait ~200 ms
    t0 = time.monotonic()
    await limiter.acquire()
    elapsed = time.monotonic() - t0
    assert elapsed >= 0.15, f"Expected ≥150ms wait, got {elapsed*1000:.0f}ms"


@pytest.mark.asyncio
async def test_rate_limiter_raises_on_invalid_rate() -> None:
    with pytest.raises(ValueError, match="requests_per_second must be > 0"):
        RateLimiter(0.0)


@respx.mock
async def test_rate_limiter_integrated_into_client() -> None:
    """BlockDbClient with max_requests_per_second wires the limiter."""
    respx.post(TOKEN_URL).mock(return_value=httpx.Response(200, json=TOKEN_RESPONSE))
    respx.post(f"{API_BASE}/evm/raw/blocks").mock(
        return_value=httpx.Response(200, json=BLOCKS_RESPONSE)
    )

    config = ClientConfig(
        client_id="cid",
        client_secret="csec",
        max_requests_per_second=100.0,  # fast enough for tests
    )
    async with BlockDbClient(config=config) as client:
        page = await client.evm.primitives.get_blocks({"chain_id": 1, "from_block": 0, "to_block": 1})

    assert page.count == 1


# ============================================================================
# RetryPolicy.retry_delays — explicit delay list
# ============================================================================


@respx.mock
async def test_explicit_retry_delays_used() -> None:
    """retry_delays overrides exponential backoff; delays are short enough not to time out."""
    delays_used: list[float] = []
    call_count = {"n": 0}

    original_sleep = asyncio.sleep

    async def mock_sleep(delay: float) -> None:
        delays_used.append(delay)
        await original_sleep(0)  # don't actually wait

    def handler(request):
        call_count["n"] += 1
        if call_count["n"] < 3:
            return httpx.Response(
                500,
                json={"error": {"code": "ERR", "message": "err", "retryable": True}},
            )
        return httpx.Response(200, json={"data": [], "cursor": None, "count": 0, "meta": {"chain_id": 1}})

    respx.post(f"{API_BASE}/evm/raw/blocks").mock(side_effect=handler)
    transport, http, _ = _make_transport(max_retries=3, retry_delays=[0.5, 2.0, 10.0])

    import unittest.mock
    with unittest.mock.patch("blockdb._transport.asyncio.sleep", side_effect=mock_sleep):
        result = await transport.post("/evm/raw/blocks", {"chain_id": 1, "from_block": 0, "to_block": 1})

    assert result["count"] == 0
    assert len(delays_used) == 2
    assert delays_used[0] == 0.5
    assert delays_used[1] == 2.0
    await http.aclose()


@respx.mock
async def test_explicit_retry_delays_clamped_to_last_value() -> None:
    """When list is shorter than max_retries, last delay is reused."""
    delays_used: list[float] = []
    call_count = {"n": 0}

    async def mock_sleep(delay: float) -> None:
        delays_used.append(delay)

    def handler(request):
        call_count["n"] += 1
        if call_count["n"] < 4:
            return httpx.Response(
                500,
                json={"error": {"code": "ERR", "message": "err", "retryable": True}},
            )
        return httpx.Response(200, json={"data": [], "cursor": None, "count": 0, "meta": {"chain_id": 1}})

    respx.post(f"{API_BASE}/evm/raw/blocks").mock(side_effect=handler)
    transport, http, _ = _make_transport(max_retries=4, retry_delays=[1.0, 5.0])

    import unittest.mock
    with unittest.mock.patch("blockdb._transport.asyncio.sleep", side_effect=mock_sleep):
        await transport.post("/evm/raw/blocks", {"chain_id": 1, "from_block": 0, "to_block": 1})

    # 3 retries, delays: 1.0, 5.0, 5.0 (last value clamped)
    assert delays_used == [1.0, 5.0, 5.0]
    await http.aclose()


# ============================================================================
# on_activity hook / RequestActivity
# ============================================================================


@respx.mock
async def test_activity_hook_fires_start_and_end_on_success() -> None:
    respx.post(TOKEN_URL).mock(return_value=httpx.Response(200, json=TOKEN_RESPONSE))
    respx.post(f"{API_BASE}/evm/raw/blocks").mock(
        return_value=httpx.Response(200, json=BLOCKS_RESPONSE)
    )

    activities: list[RequestActivity] = []

    config = ClientConfig(
        client_id="cid",
        client_secret="csec",
        on_activity=activities.append,
    )
    async with BlockDbClient(config=config) as client:
        await client.evm.primitives.get_blocks({"chain_id": 1, "from_block": 0, "to_block": 1})

    event_types = [a.event for a in activities]
    assert ActivityEvent.REQUEST_START in event_types
    assert ActivityEvent.REQUEST_END in event_types
    assert ActivityEvent.RETRY not in event_types

    end = next(a for a in activities if a.event == ActivityEvent.REQUEST_END)
    assert end.http_status == 200
    assert end.elapsed_ms is not None and end.elapsed_ms > 0
    assert end.chain_id == 1
    assert end.path == "/evm/raw/blocks"
    assert end.error is None


@respx.mock
async def test_activity_hook_fires_retry_event() -> None:
    respx.post(TOKEN_URL).mock(return_value=httpx.Response(200, json=TOKEN_RESPONSE))
    call_count = {"n": 0}

    def handler(request):
        call_count["n"] += 1
        if call_count["n"] == 1:
            return httpx.Response(
                500,
                json={"error": {"code": "ERR", "message": "err", "retryable": True}},
            )
        return httpx.Response(200, json=BLOCKS_RESPONSE)

    respx.post(f"{API_BASE}/evm/raw/blocks").mock(side_effect=handler)

    activities: list[RequestActivity] = []

    import unittest.mock

    async def instant_sleep(delay: float) -> None:
        pass

    config = ClientConfig(
        client_id="cid",
        client_secret="csec",
        retry_policy=RetryPolicy(max_retries=2, base_delay=0.0, jitter=False),
        on_activity=activities.append,
    )
    with unittest.mock.patch("blockdb._transport.asyncio.sleep", side_effect=instant_sleep):
        async with BlockDbClient(config=config) as client:
            await client.evm.primitives.get_blocks({"chain_id": 1, "from_block": 0, "to_block": 1})

    event_types = [a.event for a in activities]
    assert ActivityEvent.RETRY in event_types

    retry_act = next(a for a in activities if a.event == ActivityEvent.RETRY)
    assert retry_act.attempt == 0
    assert retry_act.error is not None


@respx.mock
async def test_activity_hook_exception_does_not_propagate() -> None:
    """A crashing on_activity hook is silently swallowed, request still succeeds."""
    respx.post(TOKEN_URL).mock(return_value=httpx.Response(200, json=TOKEN_RESPONSE))
    respx.post(f"{API_BASE}/evm/raw/blocks").mock(
        return_value=httpx.Response(200, json=BLOCKS_RESPONSE)
    )

    def bad_hook(act: RequestActivity) -> None:
        raise RuntimeError("hook crashed")

    config = ClientConfig(
        client_id="cid",
        client_secret="csec",
        on_activity=bad_hook,
    )
    async with BlockDbClient(config=config) as client:
        page = await client.evm.primitives.get_blocks({"chain_id": 1, "from_block": 0, "to_block": 1})

    assert page.count == 1
