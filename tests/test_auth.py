"""Unit tests for the TokenProvider authentication logic."""

from __future__ import annotations

import time

import httpx
import pytest
import respx

from blockdb._config import ClientConfig
from blockdb._errors import TokenRefreshError
from blockdb.auth._provider import TokenProvider, _CachedToken

TOKEN_URL = "https://user.blockdb.io/api/authorization/token"

VALID_TOKEN_RESPONSE = {
    "access_token": "access-abc",
    "refresh_token": "refresh-xyz",
    "expires_in": 900,
}


@pytest.fixture
def cfg() -> ClientConfig:
    return ClientConfig(client_id="cid", client_secret="csecret")


@pytest.fixture
def http_client():
    return httpx.AsyncClient()


# --------------------------------------------------------------------------- #
# Happy path: initial token fetch
# --------------------------------------------------------------------------- #


@respx.mock
async def test_get_token_fetches_client_credentials(cfg, http_client):
    respx.post(TOKEN_URL).mock(return_value=httpx.Response(200, json=VALID_TOKEN_RESPONSE))

    provider = TokenProvider(cfg, http_client)
    token = await provider.get_token()

    assert token == "access-abc"
    await http_client.aclose()


@respx.mock
async def test_get_token_caches_result(cfg, http_client):
    route = respx.post(TOKEN_URL).mock(return_value=httpx.Response(200, json=VALID_TOKEN_RESPONSE))

    provider = TokenProvider(cfg, http_client)
    await provider.get_token()
    await provider.get_token()  # should NOT hit the token endpoint again

    assert route.call_count == 1
    await http_client.aclose()


# --------------------------------------------------------------------------- #
# Refresh token flow
# --------------------------------------------------------------------------- #


@respx.mock
async def test_refresh_token_used_when_token_expires(cfg, http_client):
    route = respx.post(TOKEN_URL).mock(return_value=httpx.Response(200, json=VALID_TOKEN_RESPONSE))

    provider = TokenProvider(cfg, http_client)
    # Pre-seed cache with an expired token
    provider._cached = _CachedToken(
        access_token="old-token",
        refresh_token="old-refresh",
        expires_at=time.monotonic() - 10,  # already expired
    )

    token = await provider.get_token()
    assert token == "access-abc"
    # Should have made exactly one refresh call
    assert route.call_count == 1
    call_body = dict(httpx.QueryParams(route.calls[0].request.content))
    assert call_body.get("grant_type") == "refresh_token"
    await http_client.aclose()


@respx.mock
async def test_fallback_to_client_credentials_when_refresh_fails(cfg, http_client):
    """If refresh_token grant returns 400, fall back to client_credentials."""
    call_count = {"n": 0}

    def handler(request):
        call_count["n"] += 1
        body = dict(httpx.QueryParams(request.content))
        if body.get("grant_type") == "refresh_token":
            # Simulate expired refresh token
            return httpx.Response(400, json={"error": "invalid_grant"})
        return httpx.Response(200, json=VALID_TOKEN_RESPONSE)

    respx.post(TOKEN_URL).mock(side_effect=handler)

    provider = TokenProvider(cfg, http_client)
    provider._cached = _CachedToken(
        access_token="old",
        refresh_token="stale-refresh",
        expires_at=time.monotonic() - 10,
    )

    token = await provider.get_token()
    assert token == "access-abc"
    assert call_count["n"] == 2  # refresh attempt + client_credentials fallback
    await http_client.aclose()


# --------------------------------------------------------------------------- #
# Error cases
# --------------------------------------------------------------------------- #


@respx.mock
async def test_raises_token_refresh_error_on_bad_response(cfg, http_client):
    respx.post(TOKEN_URL).mock(return_value=httpx.Response(401, json={"error": "unauthorized"}))

    provider = TokenProvider(cfg, http_client)
    with pytest.raises(TokenRefreshError, match="401"):
        await provider.get_token()
    await http_client.aclose()


@respx.mock
async def test_raises_token_refresh_error_when_access_token_missing(cfg, http_client):
    respx.post(TOKEN_URL).mock(return_value=httpx.Response(200, json={"token_type": "Bearer"}))

    provider = TokenProvider(cfg, http_client)
    with pytest.raises(TokenRefreshError, match="access_token"):
        await provider.get_token()
    await http_client.aclose()


# --------------------------------------------------------------------------- #
# Invalidation
# --------------------------------------------------------------------------- #


@respx.mock
async def test_invalidate_forces_refetch(cfg, http_client):
    route = respx.post(TOKEN_URL).mock(return_value=httpx.Response(200, json=VALID_TOKEN_RESPONSE))

    provider = TokenProvider(cfg, http_client)
    await provider.get_token()
    await provider.invalidate()
    await provider.get_token()  # must refetch

    assert route.call_count == 2
    await http_client.aclose()
