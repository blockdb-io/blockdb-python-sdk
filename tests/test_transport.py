"""Unit tests for AsyncTransport — retry logic and error mapping."""

from __future__ import annotations

import httpx
import pytest
import respx

from blockdb._config import ClientConfig, RetryPolicy
from blockdb._errors import (
    AuthError,
    BlockDbError,
    ForbiddenError,
    NotFoundError,
    PayloadTooLargeError,
    RateLimitError,
    ServerError,
    ValidationError,
)
from blockdb._transport import AsyncTransport
from blockdb.auth._provider import TokenProvider, _CachedToken
import time

TOKEN_URL = "https://user.blockdb.io/api/authorization/token"
API_BASE = "https://api.blockdb.io/v1"


def _make_transport(max_retries: int = 0, base_delay: float = 0.0):
    cfg = ClientConfig(
        client_id="cid",
        client_secret="csec",
        retry_policy=RetryPolicy(max_retries=max_retries, base_delay=base_delay, jitter=False),
    )
    http = httpx.AsyncClient()
    provider = TokenProvider(cfg, http)
    # Pre-seed a valid token so we don't need to hit the token endpoint
    provider._cached = _CachedToken(
        access_token="valid-token",
        refresh_token=None,
        expires_at=time.monotonic() + 900,
    )
    transport = AsyncTransport(cfg, provider, http)
    return transport, http


@pytest.fixture(autouse=True)
def mock_token_endpoint():
    with respx.mock(assert_all_called=False):
        respx.post(TOKEN_URL).mock(
            return_value=httpx.Response(200, json={"access_token": "tok", "expires_in": 900})
        )
        yield


# --------------------------------------------------------------------------- #
# Successful response
# --------------------------------------------------------------------------- #

@respx.mock
async def test_post_returns_parsed_json():
    respx.post(f"{API_BASE}/evm/raw/blocks").mock(
        return_value=httpx.Response(200, json={"data": [], "cursor": None, "count": 0, "meta": {"chain_id": 1}})
    )
    transport, http = _make_transport()
    result = await transport.post("/evm/raw/blocks", {"chain_id": 1, "from_block": 0, "to_block": 1})
    assert result["count"] == 0
    await http.aclose()


# --------------------------------------------------------------------------- #
# Error mapping
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("status,exc_class", [
    (400, ValidationError),
    (401, AuthError),
    (403, ForbiddenError),
    (404, NotFoundError),
    (413, PayloadTooLargeError),
    (429, RateLimitError),
    (500, ServerError),
    (503, ServerError),
])
@respx.mock
async def test_http_errors_raise_correct_exception(status, exc_class):
    respx.post(f"{API_BASE}/evm/raw/blocks").mock(
        return_value=httpx.Response(status, json={"error": {"code": "ERR", "message": "oops", "http_status": status}})
    )
    transport, http = _make_transport()
    with pytest.raises(exc_class):
        await transport.post("/evm/raw/blocks", {"chain_id": 1, "from_block": 0, "to_block": 1})
    await http.aclose()


# --------------------------------------------------------------------------- #
# Retry logic
# --------------------------------------------------------------------------- #

@respx.mock
async def test_retries_on_500_then_succeeds():
    call_count = {"n": 0}

    def handler(request):
        call_count["n"] += 1
        if call_count["n"] < 3:
            return httpx.Response(500, json={"error": {"code": "INTERNAL_SERVER_ERROR", "message": "err", "http_status": 500, "retryable": True}})
        return httpx.Response(200, json={"data": [], "cursor": None, "count": 0, "meta": {"chain_id": 1}})

    respx.post(f"{API_BASE}/evm/raw/blocks").mock(side_effect=handler)
    transport, http = _make_transport(max_retries=3, base_delay=0.0)
    result = await transport.post("/evm/raw/blocks", {"chain_id": 1, "from_block": 0, "to_block": 1})
    assert result["count"] == 0
    assert call_count["n"] == 3
    await http.aclose()


@respx.mock
async def test_raises_after_exhausting_retries():
    respx.post(f"{API_BASE}/evm/raw/blocks").mock(
        return_value=httpx.Response(
            500,
            json={"error": {"code": "INTERNAL_SERVER_ERROR", "message": "err", "http_status": 500, "retryable": True}},
        )
    )
    transport, http = _make_transport(max_retries=2, base_delay=0.0)
    with pytest.raises(ServerError):
        await transport.post("/evm/raw/blocks", {"chain_id": 1, "from_block": 0, "to_block": 1})
    await http.aclose()


@respx.mock
async def test_respects_retry_after_on_rate_limit():
    call_count = {"n": 0}

    def handler(request):
        call_count["n"] += 1
        if call_count["n"] == 1:
            return httpx.Response(
                429,
                json={"error": {"code": "RATE_LIMIT_EXCEEDED", "message": "limit", "http_status": 429, "retryable": True, "details": {"retry_after_seconds": 0.01}}},
            )
        return httpx.Response(200, json={"data": [], "cursor": None, "count": 0, "meta": {"chain_id": 1}})

    respx.post(f"{API_BASE}/evm/raw/blocks").mock(side_effect=handler)
    transport, http = _make_transport(max_retries=1, base_delay=0.0)
    result = await transport.post("/evm/raw/blocks", {"chain_id": 1, "from_block": 0, "to_block": 1})
    assert result["count"] == 0
    assert call_count["n"] == 2
    await http.aclose()


# --------------------------------------------------------------------------- #
# retryable_status_codes drives retries independently of payload flag
# --------------------------------------------------------------------------- #

@respx.mock
async def test_retries_on_status_code_in_policy():
    """500 with retryable=False in payload is still retried because 500 is in
    the default retryable_status_codes set."""
    call_count = {"n": 0}

    def handler(request):
        call_count["n"] += 1
        if call_count["n"] < 2:
            return httpx.Response(
                500,
                json={"error": {"code": "INTERNAL_SERVER_ERROR", "message": "err", "retryable": False}},
            )
        return httpx.Response(200, json={"data": [], "cursor": None, "count": 0, "meta": {"chain_id": 1}})

    respx.post(f"{API_BASE}/evm/raw/blocks").mock(side_effect=handler)
    transport, http = _make_transport(max_retries=2, base_delay=0.0)
    result = await transport.post("/evm/raw/blocks", {"chain_id": 1, "from_block": 0, "to_block": 1})
    assert call_count["n"] == 2
    assert result["count"] == 0
    await http.aclose()


# --------------------------------------------------------------------------- #
# 401 invalidates token cache
# --------------------------------------------------------------------------- #

@respx.mock
async def test_401_invalidates_token_cache():
    respx.post(f"{API_BASE}/evm/raw/blocks").mock(
        return_value=httpx.Response(
            401,
            json={"error": {"code": "UNAUTHORIZED", "message": "bad token", "http_status": 401}},
        )
    )
    transport, http = _make_transport()
    with pytest.raises(AuthError):
        await transport.post("/evm/raw/blocks", {"chain_id": 1, "from_block": 0, "to_block": 1})
    # Token cache should be cleared
    assert transport._token_provider._cached is None
    await http.aclose()
