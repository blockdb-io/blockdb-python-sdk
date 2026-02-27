"""Integration tests against the live BlockDB API.

Run with:
    pytest -m integration

Requires:
    BLOCKDB_CLIENT_ID, BLOCKDB_CLIENT_SECRET environment variables.
"""

from __future__ import annotations

import asyncio
from typing import Any

import pytest

from blockdb import (
    ActivityEvent,
    BlockDbClient,
    ClientConfig,
    DeserializationError,
    RequestActivity,
    async_pages,
)
from blockdb._config import RetryPolicy


pytestmark = pytest.mark.integration


# --------------------------------------------------------------------------- #
# Authentication
# --------------------------------------------------------------------------- #


@pytest.mark.asyncio
async def test_auth_token_acquired(int_config: ClientConfig) -> None:
    """Token provider successfully acquires a non-empty bearer token."""
    async with BlockDbClient(config=int_config) as client:
        token = await client._token_provider.get_token()
    assert isinstance(token, str)
    assert len(token) > 20


@pytest.mark.asyncio
async def test_auth_token_cached(int_config: ClientConfig) -> None:
    """Second get_token() call returns same token without round-tripping."""
    async with BlockDbClient(config=int_config) as client:
        token1 = await client._token_provider.get_token()
        token2 = await client._token_provider.get_token()
    assert token1 == token2


# --------------------------------------------------------------------------- #
# Primitives — blocks
# --------------------------------------------------------------------------- #


@pytest.mark.asyncio
async def test_get_blocks_returns_results(
    int_config: ClientConfig,
    chain_id: int,
    from_block: int,
    to_block: int,
) -> None:
    """get_blocks with a narrow range returns typed Block objects."""
    async with BlockDbClient(config=int_config) as client:
        page = await client.evm.primitives.get_blocks({
            "chain_id": chain_id,
            "from_block": from_block,
            "to_block": to_block,
        })

    assert page.count >= 0
    assert isinstance(page.data, list)
    if page.data:
        block = page.data[0]
        assert isinstance(block.block_number, int)
        assert block.block_hash.startswith("0x")
        assert block.block_number >= from_block
        assert block.block_number <= to_block


@pytest.mark.asyncio
async def test_get_blocks_no_deserialization_errors(
    int_config: ClientConfig,
    chain_id: int,
    from_block: int,
    to_block: int,
) -> None:
    """Live API response never triggers DeserializationError."""
    async with BlockDbClient(config=int_config) as client:
        try:
            await client.evm.primitives.get_blocks({
                "chain_id": chain_id,
                "from_block": from_block,
                "to_block": to_block,
            })
        except DeserializationError as exc:
            pytest.fail(f"DeserializationError on live response: {exc}")


# --------------------------------------------------------------------------- #
# Primitives — transactions
# --------------------------------------------------------------------------- #


@pytest.mark.asyncio
async def test_get_transactions_for_block(
    int_config: ClientConfig,
    chain_id: int,
    from_block: int,
    to_block: int,
) -> None:
    """get_transactions returns typed Transaction objects for a block range."""
    async with BlockDbClient(config=int_config) as client:
        page = await client.evm.primitives.get_transactions({
            "chain_id": chain_id,
            "from_block": from_block,
            "to_block": to_block,
        })

    assert page.count >= 0
    if page.data:
        tx = page.data[0]
        assert tx.tx_hash.startswith("0x")
        assert isinstance(tx.block_number, int)


# --------------------------------------------------------------------------- #
# Pagination
# --------------------------------------------------------------------------- #


@pytest.mark.asyncio
async def test_cursor_pagination_two_pages(
    int_config: ClientConfig,
    chain_id: int,
    from_block: int,
    to_block: int,
) -> None:
    """async_pages iterates correctly when a second page is available."""
    # Request a tiny page limit to force pagination
    request = {
        "chain_id": chain_id,
        "from_block": from_block,
        "to_block": to_block,
        "limit": 1,
    }
    pages_seen = 0
    records_seen = 0

    async with BlockDbClient(config=int_config) as client:
        async for page in async_pages(
            client.evm.primitives.get_blocks,
            request,
            max_pages=2,
        ):
            pages_seen += 1
            records_seen += len(page.data)
            if page.cursor is None:
                break

    assert pages_seen >= 1
    assert records_seen >= 1


# --------------------------------------------------------------------------- #
# Rate limiter — concurrent requests do not drop
# --------------------------------------------------------------------------- #


@pytest.mark.asyncio
async def test_rate_limiter_does_not_drop_requests(
    chain_id: int,
    from_block: int,
    to_block: int,
    int_config: ClientConfig,
) -> None:
    """5 concurrent requests all complete when max_requests_per_second=5."""
    import dataclasses

    config = dataclasses.replace(int_config, max_requests_per_second=5.0)
    request = {
        "chain_id": chain_id,
        "from_block": from_block,
        "to_block": to_block,
    }

    async with BlockDbClient(config=config) as client:
        results = await asyncio.gather(*[
            client.evm.primitives.get_blocks(request)
            for _ in range(5)
        ])

    assert len(results) == 5
    for page in results:
        assert page.count >= 0


# --------------------------------------------------------------------------- #
# Telemetry hooks
# --------------------------------------------------------------------------- #


@pytest.mark.asyncio
async def test_activity_hook_fires_start_and_end(
    int_config: ClientConfig,
    chain_id: int,
    from_block: int,
    to_block: int,
) -> None:
    """on_activity hook receives REQUEST_START and REQUEST_END for a successful call."""
    import dataclasses

    events: list[RequestActivity] = []

    def capture(act: RequestActivity) -> None:
        events.append(act)

    config = dataclasses.replace(int_config, on_activity=capture)

    async with BlockDbClient(config=config) as client:
        await client.evm.primitives.get_blocks({
            "chain_id": chain_id,
            "from_block": from_block,
            "to_block": to_block,
        })

    event_types = [e.event for e in events]
    assert ActivityEvent.REQUEST_START in event_types
    assert ActivityEvent.REQUEST_END in event_types

    end_event = next(e for e in events if e.event == ActivityEvent.REQUEST_END)
    assert end_event.http_status == 200
    assert end_event.elapsed_ms is not None
    assert end_event.elapsed_ms > 0
    assert end_event.chain_id == chain_id
    assert end_event.error is None
