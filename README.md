# blockdb-python-sdk

Official Python SDK for the [BlockDB API](https://docs.blockdb.io).

## Features

- **Async-first** — built on `httpx`, every method is `async/await`
- **Sync wrappers** — drop-in synchronous facade via `SyncBlockDbClient`
- **OAuth 2.0** — automatic token acquisition, refresh, and in-memory caching
- **Typed models** — `dataclass`-based request/response types for all endpoints
- **Automatic retries** — configurable exponential back-off for 429/5xx errors
- **Cursor pagination** — `async_pages()` helper iterates all pages automatically
- **Structured errors** — `BlockDbError` hierarchy maps every HTTP error code
- **Minimal dependencies** — only `httpx`

## Requirements

- Python 3.11+
- `httpx >= 0.27`

## Installation

```bash
pip install blockdb
```

## Quickstart

### Async (recommended)

```python
import asyncio
from blockdb import BlockDbClient
from blockdb.evm.primitives import BlocksRequest

async def main():
    async with BlockDbClient(
        client_id="YOUR_CLIENT_ID",
        client_secret="YOUR_CLIENT_SECRET",
    ) as client:
        # Fetch a page of blocks
        page = await client.evm.primitives.get_blocks(
            BlocksRequest(
                chain_id=1,
                from_block=20_000_000,
                to_block=20_000_100,
                limit=100,
            )
        )
        for block in page.data:
            print(block.block_number, block.timestamp_utc)

asyncio.run(main())
```

### Synchronous wrapper

```python
from blockdb import SyncBlockDbClient

with SyncBlockDbClient(client_id="...", client_secret="...") as client:
    page = client.evm.primitives.get_blocks(
        {"chain_id": 1, "from_block": 20_000_000, "to_block": 20_000_100}
    )
    print(page.count)
```

## Pagination

Use the `async_pages()` helper to iterate over all pages transparently:

```python
from blockdb import BlockDbClient, async_pages

async with BlockDbClient(client_id="...", client_secret="...") as client:
    async for page in async_pages(
        client.evm.primitives.get_blocks,
        {"chain_id": 1, "from_block": 18_000_000, "to_block": 19_000_000},
    ):
        print(f"Got {page.count} blocks (cursor={page.cursor})")
```

## Error handling

```python
from blockdb import BlockDbClient, RateLimitError, ServerError, ValidationError

async with BlockDbClient(client_id="...", client_secret="...") as client:
    try:
        page = await client.evm.primitives.get_blocks({"chain_id": 1})
    except ValidationError as e:
        print(f"Bad request [{e.code}]: {e.message}")
        print("Hint:", e.hint)
    except RateLimitError as e:
        print(f"Rate limited — retry after {e.retry_after_seconds}s")
    except ServerError as e:
        print(f"Server error: {e.message}")
```

## Configuration

Full control via `ClientConfig`:

```python
from blockdb import BlockDbClient, ClientConfig, RetryPolicy

config = ClientConfig(
    client_id="YOUR_CLIENT_ID",
    client_secret="YOUR_CLIENT_SECRET",
    base_url="https://api.blockdb.io/v1",
    token_url="https://user.blockdb.io/api/authorization/token",
    scopes="offline_access api",
    timeout=30.0,
    connect_timeout=10.0,
    retry_policy=RetryPolicy(
        max_retries=5,
        base_delay=1.0,
        max_delay=60.0,
        jitter=True,
    ),
    on_request=lambda method, url, body: print(f"→ {method} {url}"),
    on_response=lambda status, url, body: print(f"← {status} {url}"),
)

async with BlockDbClient(config=config) as client:
    ...
```

### Injecting a custom HTTP client

Useful for testing, connection pooling, or proxy configuration:

```python
import httpx
from blockdb import BlockDbClient

custom_http = httpx.AsyncClient(proxies={"all://": "http://my-proxy:8080"})
client = BlockDbClient(client_id="...", client_secret="...", http_client=custom_http)
```

## Endpoint Reference

All endpoints live under `client.evm.<category>`:

| Category | Sub-client | Methods |
|---|---|---|
| Primitives | `client.evm.primitives` | `get_blocks`, `get_blocks_summary`, `get_transactions`, `get_logs`, `get_contracts`, `get_function_results` |
| Entities | `client.evm.entities` | `get_tokens_erc20`, `get_tokens_erc721`, `get_tokens_erc1155`, `get_pools`, `get_fee_terms` |
| Reserves | `client.evm.reserves` | `get_reserves` |
| Swaps | `client.evm.swaps` | `get_swap_fees` |
| Yields | `client.evm.yields` | `get_yields`, `get_yields_ranges` |
| Prices | `client.evm.prices` | `get_crypto_ohlc`, `get_crypto_vwap`, `get_crypto_lwap`, `get_crypto_depth`, `get_crypto_prints`, `get_crypto_impact_grid`, `get_fiat_ohlc`, `get_fiat_vwap` |
| Lineage | `client.evm.lineage` | `get_record`, `get_genesis`, `get_parents` |
| Verification | `client.evm.verification` | `verify_receipt_root`, `verify_logs_bloom` |
| Transfers | `client.evm.transfers` | `get_token_transfers` |
| TVL | `client.evm.tvl` | `get_tvl_usd` |

## Development

```bash
# Install with dev extras
pip install -e ".[dev]"

# Run tests
pytest

# Run a specific test file
pytest tests/test_auth.py -v
```

## Architecture

```
src/blockdb/
├── __init__.py           # Public API surface
├── client.py             # BlockDbClient (entry point)
├── _config.py            # ClientConfig + RetryPolicy
├── _errors.py            # Exception hierarchy
├── _pagination.py        # PagedResponse, async_pages
├── _transport.py         # AsyncTransport (httpx + retry)
├── _sync.py              # SyncBlockDbClient, run_sync
├── auth/
│   └── _provider.py      # TokenProvider (OAuth 2.0 lifecycle)
└── evm/
    ├── _client.py         # EvmClient (namespace aggregator)
    ├── _models.py         # Shared EVM models (meta, window)
    ├── primitives/        # Blocks, Transactions, Logs, Contracts, FunctionResults
    ├── entities/          # ERC-20/721/1155 tokens, Pools, FeeTerms
    ├── reserves/          # AMM pool reserve snapshots
    ├── swaps/             # Per-swap fee accounting
    ├── yields/            # Rolling yield predictions
    ├── prices/            # Spot prices (OHLC, VWAP, LWAP, Depth, Prints, Grid, Fiat)
    ├── lineage/           # Record provenance (record, genesis, parents)
    ├── verification/      # Cryptographic verification (receipt root, logs bloom)
    ├── transfers/         # Token transfer events
    └── tvl/               # Total Value Locked
```

## License

MIT
