"""BlockDB Python SDK

Official client library for the BlockDB API.  Provides typed async (and
optional sync) access to all EVM blockchain data endpoints.

Quickstart::

    import asyncio
    from blockdb import BlockDbClient

    async def main():
        async with BlockDbClient(
            client_id="YOUR_CLIENT_ID",
            client_secret="YOUR_CLIENT_SECRET",
        ) as client:
            page = await client.evm.primitives.get_blocks({
                "chain_id": 1,
                "from_block": 20_000_000,
                "to_block": 20_000_100,
            })
            for block in page.data:
                print(block.block_number, block.block_hash)

    asyncio.run(main())
"""

from ._config import ClientConfig, RetryPolicy
from ._errors import (
    AuthError,
    BlockDbError,
    DeserializationError,
    ForbiddenError,
    NotFoundError,
    PayloadTooLargeError,
    RateLimitError,
    ServerError,
    TokenRefreshError,
    ValidationError,
)
from ._pagination import PagedResponse, async_pages
from ._sync import SyncBlockDbClient
from ._telemetry import ActivityEvent, RequestActivity
from .client import BlockDbClient

__version__ = "0.1.0"

__all__ = [
    # Main clients
    "BlockDbClient",
    "SyncBlockDbClient",
    # Configuration
    "ClientConfig",
    "RetryPolicy",
    # Pagination helpers
    "PagedResponse",
    "async_pages",
    # Telemetry / activity hooks
    "ActivityEvent",
    "RequestActivity",
    # Exceptions
    "BlockDbError",
    "AuthError",
    "DeserializationError",
    "ForbiddenError",
    "NotFoundError",
    "PayloadTooLargeError",
    "RateLimitError",
    "ServerError",
    "TokenRefreshError",
    "ValidationError",
]
