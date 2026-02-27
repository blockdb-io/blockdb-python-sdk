"""Top-level BlockDbClient — the single entry point into the SDK."""

from __future__ import annotations

from types import TracebackType

import httpx

from .auth._provider import TokenProvider
from ._config import ClientConfig
from ._ratelimit import RateLimiter
from ._transport import AsyncTransport
from .evm._client import EvmClient


class BlockDbClient:
    """Official Python client for the BlockDB API.

    Supports both context-manager and manual lifecycle patterns.

    **Context manager (recommended)**::

        async with BlockDbClient(client_id="...", client_secret="...") as client:
            page = await client.evm.primitives.get_blocks(
                {"chain_id": 1, "from_block": 20_000_000, "to_block": 20_000_100}
            )

    **Manual lifecycle**::

        client = BlockDbClient(client_id="...", client_secret="...")
        try:
            page = await client.evm.primitives.get_blocks(...)
        finally:
            await client.aclose()

    Args:
        client_id:     OAuth 2.0 client ID.
        client_secret: OAuth 2.0 client secret.
        config:        Optional :class:`~blockdb._config.ClientConfig` for
                       full control.  If supplied, ``client_id`` and
                       ``client_secret`` in the config take precedence over
                       the positional arguments.
        http_client:   Custom :class:`httpx.AsyncClient` to inject.  Useful
                       for testing or when you need connection pooling
                       across multiple SDK instances.
    """

    def __init__(
        self,
        client_id: str = "",
        client_secret: str = "",
        *,
        config: ClientConfig | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        if config is None:
            if not client_id or not client_secret:
                raise ValueError("client_id and client_secret are required")
            config = ClientConfig(client_id=client_id, client_secret=client_secret)

        self._config = config
        self._owns_http = http_client is None
        self._http = http_client or httpx.AsyncClient(
            timeout=httpx.Timeout(
                timeout=config.timeout,
                connect=config.connect_timeout,
            ),
        )
        self._token_provider = TokenProvider(config, self._http)
        limiter = (
            RateLimiter(config.max_requests_per_second)
            if config.max_requests_per_second is not None
            else None
        )
        self._transport = AsyncTransport(config, self._token_provider, self._http, limiter)

        # Public namespace
        self.evm = EvmClient(self._transport)

    # ------------------------------------------------------------------ #
    # Lifecycle
    # ------------------------------------------------------------------ #

    async def aclose(self) -> None:
        """Release the underlying HTTP client.

        Must be called when not using the context manager.
        """
        if self._owns_http:
            await self._http.aclose()

    async def __aenter__(self) -> "BlockDbClient":
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        await self.aclose()

    # ------------------------------------------------------------------ #
    # Convenience
    # ------------------------------------------------------------------ #

    @property
    def config(self) -> ClientConfig:
        """The active :class:`~blockdb._config.ClientConfig`."""
        return self._config
