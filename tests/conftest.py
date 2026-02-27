"""Shared pytest fixtures for the BlockDB SDK test suite."""

from __future__ import annotations

import pytest
import respx
import httpx

from blockdb import BlockDbClient
from blockdb._config import ClientConfig, RetryPolicy


TOKEN_URL = "https://user.blockdb.io/api/authorization/token"
API_BASE = "https://api.blockdb.io/v1"

FAKE_ACCESS_TOKEN = "fake-access-token"
FAKE_REFRESH_TOKEN = "fake-refresh-token"

TOKEN_RESPONSE = {
    "access_token": FAKE_ACCESS_TOKEN,
    "refresh_token": FAKE_REFRESH_TOKEN,
    "expires_in": 900,
    "token_type": "Bearer",
}


@pytest.fixture
def config() -> ClientConfig:
    return ClientConfig(
        client_id="test-client-id",
        client_secret="test-client-secret",
        retry_policy=RetryPolicy(max_retries=0),  # no retries in tests by default
    )


@pytest.fixture
def mock_router(config: ClientConfig):
    """A respx router with the token endpoint pre-mocked."""
    with respx.mock(base_url=API_BASE, assert_all_called=False) as router:
        # Always stub token endpoint
        respx.post(TOKEN_URL).mock(return_value=httpx.Response(200, json=TOKEN_RESPONSE))
        yield router


@pytest.fixture
async def client(config: ClientConfig, mock_router):
    """A BlockDbClient wired to a real httpx client but with mocked network."""
    async with BlockDbClient(config=config) as c:
        yield c
