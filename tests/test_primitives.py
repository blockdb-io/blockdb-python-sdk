"""Integration-style tests for PrimitivesClient using mocked HTTP."""

from __future__ import annotations

import httpx
import pytest
import respx
import time

from blockdb import BlockDbClient, PagedResponse, async_pages
from blockdb._config import ClientConfig, RetryPolicy
from blockdb.auth._provider import _CachedToken
from blockdb.evm.primitives._models import (
    Block,
    BlocksRequest,
    Transaction,
    TransactionsRequest,
    Log,
    LogsRequest,
)

TOKEN_URL = "https://user.blockdb.io/api/authorization/token"
API_BASE = "https://api.blockdb.io/v1"

BLOCKS_RESPONSE = {
    "meta": {
        "chain_id": 1,
        "request_window": {"from_block": 12345678, "to_block": 12345999},
        "filters": {},
    },
    "data": [
        {
            "block_number": 12345678,
            "block_hash": "7b5c0972efb6a0b5be4a4d4a0de5d1abd922478a53f32b2c717a800c862ba9e0",
            "parent_block_hash": "f78e26c5959a94d6a62ed3837f5dcecf0d3761bf0a502e12a08fd7bc44c8568d",
            "receipt_root": "b4d8cfe4b87590afe7ed95fbf7798142e8fb1ce86307ff0eb6580b8bc23de92f",
            "miner": "0000000000000000000000000000000000000000",
            "gas_limit": 30000000,
            "extra_data": "636c61737369635f657468657265756d",
            "size": 124836,
            "timestamp_utc": "2025-11-11T18:42:15.123Z",
            "_tracing_id": "010200000000000000000000000000000000",
            "_computed_receipt_root": "b4d8cfe4b87590afe7ed95fbf7798142e8fb1ce86307ff0eb6580b8bc23de92f",
            "_computed_receipt_timestamp_utc": "2025-11-11T18:43:00.000Z",
            "_created_at": "2025-11-11T18:42:15.123Z",
            "_updated_at": "2025-11-11T18:42:15.123Z",
        }
    ],
    "cursor": None,
    "count": 1,
}

TRANSACTIONS_RESPONSE = {
    "meta": {
        "chain_id": 1,
        "request_window": {"from_block": 12345678, "to_block": 12345999},
        "filters": {},
    },
    "data": [
        {
            "block_number": 12345678,
            "block_time": "2025-11-11T18:42:15.123Z",
            "tx_hash": "7b5c0972efb6a0b5be4a4d4a0de5d1abd922478a53f32b2c717a800c862ba9e0",
            "tx_index": 4,
            "from_address": "0000000000000000000000000000000000000000",
            "to_address": "0000000000000000000000000000000000000001",
            "created_contract_address": None,
            "gas_used": 21000,
            "effective_gas_price_wei": "1234567890123456789",
            "status_success": True,
            "root": None,
            "tx_type": 2,
            "_tracing_id": "010200000000000000000000000000000000",
            "_created_at": "2025-11-11T18:42:15.123Z",
            "_updated_at": "2025-11-11T18:42:15.123Z",
        }
    ],
    "cursor": None,
    "count": 1,
}


def _make_client():
    cfg = ClientConfig(
        client_id="cid",
        client_secret="csec",
        retry_policy=RetryPolicy(max_retries=0),
    )
    http = httpx.AsyncClient()
    client = BlockDbClient(config=cfg, http_client=http)
    # Pre-seed token
    client._token_provider._cached = _CachedToken(
        access_token="tok",
        refresh_token=None,
        expires_at=time.monotonic() + 900,
    )
    return client, http


# --------------------------------------------------------------------------- #
# Blocks
# --------------------------------------------------------------------------- #

@respx.mock
async def test_get_blocks_returns_typed_page():
    respx.post(f"{API_BASE}/evm/raw/blocks").mock(
        return_value=httpx.Response(200, json=BLOCKS_RESPONSE)
    )
    client, http = _make_client()
    page = await client.evm.primitives.get_blocks(
        BlocksRequest(chain_id=1, from_block=12345678, to_block=12345999)
    )
    assert isinstance(page, PagedResponse)
    assert page.count == 1
    assert len(page.data) == 1
    block = page.data[0]
    assert isinstance(block, Block)
    assert block.block_number == 12345678
    assert block.gas_limit == 30_000_000
    await http.aclose()


@respx.mock
async def test_get_blocks_accepts_dict_body():
    respx.post(f"{API_BASE}/evm/raw/blocks").mock(
        return_value=httpx.Response(200, json=BLOCKS_RESPONSE)
    )
    client, http = _make_client()
    page = await client.evm.primitives.get_blocks(
        {"chain_id": 1, "from_block": 12345678, "to_block": 12345999}
    )
    assert page.count == 1
    await http.aclose()


# --------------------------------------------------------------------------- #
# Pagination helpers
# --------------------------------------------------------------------------- #

@respx.mock
async def test_async_pages_iterates_until_cursor_none():
    page1 = {**BLOCKS_RESPONSE, "cursor": "tok-page-2", "count": 1}
    page2 = {**BLOCKS_RESPONSE, "cursor": None, "count": 1}
    call_count = {"n": 0}

    def handler(request):
        call_count["n"] += 1
        return httpx.Response(200, json=page1 if call_count["n"] == 1 else page2)

    respx.post(f"{API_BASE}/evm/raw/blocks").mock(side_effect=handler)
    client, http = _make_client()
    pages = []
    async for page in async_pages(
        client.evm.primitives.get_blocks,
        {"chain_id": 1, "from_block": 12345678, "to_block": 12345999},
    ):
        pages.append(page)

    assert len(pages) == 2
    assert call_count["n"] == 2
    await http.aclose()


@respx.mock
async def test_async_pages_respects_max_pages():
    # Server would keep returning cursor, but max_pages=1 stops us
    page1 = {**BLOCKS_RESPONSE, "cursor": "tok-page-2", "count": 1}
    respx.post(f"{API_BASE}/evm/raw/blocks").mock(
        return_value=httpx.Response(200, json=page1)
    )
    client, http = _make_client()
    pages = []
    async for page in async_pages(
        client.evm.primitives.get_blocks,
        {"chain_id": 1, "from_block": 12345678, "to_block": 12345999},
        max_pages=1,
    ):
        pages.append(page)
    assert len(pages) == 1
    await http.aclose()


# --------------------------------------------------------------------------- #
# Transactions
# --------------------------------------------------------------------------- #

@respx.mock
async def test_get_transactions_returns_typed_page():
    respx.post(f"{API_BASE}/evm/raw/transactions").mock(
        return_value=httpx.Response(200, json=TRANSACTIONS_RESPONSE)
    )
    client, http = _make_client()
    page = await client.evm.primitives.get_transactions(
        TransactionsRequest(chain_id=1, from_block=12345678, to_block=12345999)
    )
    assert isinstance(page, PagedResponse)
    tx = page.data[0]
    assert isinstance(tx, Transaction)
    assert tx.tx_hash == "7b5c0972efb6a0b5be4a4d4a0de5d1abd922478a53f32b2c717a800c862ba9e0"
    assert tx.status_success is True
    await http.aclose()


# --------------------------------------------------------------------------- #
# Authorization header is sent
# --------------------------------------------------------------------------- #

@respx.mock
async def test_bearer_token_in_request_headers():
    route = respx.post(f"{API_BASE}/evm/raw/blocks").mock(
        return_value=httpx.Response(200, json=BLOCKS_RESPONSE)
    )
    client, http = _make_client()
    await client.evm.primitives.get_blocks(
        {"chain_id": 1, "from_block": 0, "to_block": 100}
    )
    sent_auth = route.calls[0].request.headers.get("authorization", "")
    assert sent_auth == "Bearer tok"
    await http.aclose()
