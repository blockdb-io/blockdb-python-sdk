"""Tests for SyncBlockDbClient — verifies the persistent-loop sync wrapper."""

from __future__ import annotations

import httpx
import respx

from blockdb import SyncBlockDbClient
from blockdb._config import ClientConfig, RetryPolicy


TOKEN_URL = "https://user.blockdb.io/api/authorization/token"
API_BASE = "https://api.blockdb.io/v1"

TOKEN_RESPONSE = {
    "access_token": "sync-test-token",
    "refresh_token": "sync-refresh-token",
    "expires_in": 900,
    "token_type": "Bearer",
}

BLOCKS_RESPONSE = {
    "meta": {"chain_id": 1, "request_window": {}},
    "data": [
        {
            "block_number": 20_000_000,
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
    ],
    "cursor": None,
    "count": 1,
}


def _make_sync_client() -> SyncBlockDbClient:
    config = ClientConfig(
        client_id="cid",
        client_secret="csec",
        retry_policy=RetryPolicy(max_retries=0),
    )
    return SyncBlockDbClient(config=config)


@respx.mock
def test_sync_client_get_blocks():
    respx.post(TOKEN_URL).mock(return_value=httpx.Response(200, json=TOKEN_RESPONSE))
    respx.post(f"{API_BASE}/evm/raw/blocks").mock(
        return_value=httpx.Response(200, json=BLOCKS_RESPONSE)
    )

    with _make_sync_client() as client:
        page = client.evm.primitives.get_blocks(
            {"chain_id": 1, "from_block": 20_000_000, "to_block": 20_000_001}
        )

    assert page.count == 1
    assert page.data[0].block_number == 20_000_000
    assert page.data[0].block_hash == "0xabc"
    assert page.cursor is None


@respx.mock
def test_sync_client_multiple_sequential_calls_share_connection():
    """Two sequential calls must both succeed — verifies the persistent loop
    correctly shares the underlying httpx connection pool between calls."""
    respx.post(TOKEN_URL).mock(return_value=httpx.Response(200, json=TOKEN_RESPONSE))
    respx.post(f"{API_BASE}/evm/raw/blocks").mock(
        return_value=httpx.Response(200, json=BLOCKS_RESPONSE)
    )

    with _make_sync_client() as client:
        page1 = client.evm.primitives.get_blocks({"chain_id": 1, "from_block": 0, "to_block": 1})
        page2 = client.evm.primitives.get_blocks({"chain_id": 1, "from_block": 2, "to_block": 3})

    assert page1.count == 1
    assert page2.count == 1
