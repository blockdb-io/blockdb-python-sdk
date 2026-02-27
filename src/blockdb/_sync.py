"""Synchronous wrappers around async SDK methods.

For use in scripts, notebooks, or frameworks that cannot run ``asyncio``.

:class:`SyncBlockDbClient` runs a dedicated background event loop in a daemon
thread so that all calls share the same loop and the same connection pool —
the same model used by ``httpx``'s own ``Client`` implementation.

Example::

    from blockdb import SyncBlockDbClient

    with SyncBlockDbClient(client_id="...", client_secret="...") as client:
        page = client.evm.primitives.get_blocks(
            {"chain_id": 1, "from_block": 20_000_000, "to_block": 20_000_100}
        )
        for block in page.data:
            print(block.block_number)

.. note::

    Do **not** call ``SyncBlockDbClient`` methods from inside an already-running
    ``asyncio`` event loop (e.g. Jupyter notebooks or async test frameworks).
    In those environments, use :class:`~blockdb.BlockDbClient` directly with
    ``await``.
"""

from __future__ import annotations

import asyncio
import concurrent.futures
import inspect
import logging
import threading
from typing import Any, Callable, Coroutine, TypeVar

logger = logging.getLogger("blockdb")

from ._config import ClientConfig
from .client import BlockDbClient

T = TypeVar("T")


class _LoopThread:
    """A background thread that owns a persistent ``asyncio`` event loop.

    All coroutines submitted via :meth:`run` execute in this single loop,
    enabling safe connection reuse through httpx's async connection pool.
    """

    def __init__(self) -> None:
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(
            target=self._run_forever,
            name="blockdb-sync-loop",
            daemon=True,
        )
        self._thread.start()

    def _run_forever(self) -> None:
        asyncio.set_event_loop(self._loop)
        self._loop.run_forever()

    def run(self, coro: Coroutine[Any, Any, T], timeout: float | None = None) -> T:
        """Submit *coro* to the background loop and block until it completes."""
        future: concurrent.futures.Future[T] = asyncio.run_coroutine_threadsafe(
            coro, self._loop
        )
        return future.result(timeout=timeout)

    def stop(self) -> None:
        """Stop the background loop and join the thread."""
        self._loop.call_soon_threadsafe(self._loop.stop)
        self._thread.join(timeout=10)
        if self._thread.is_alive():
            logger.warning(
                "Background event loop thread '%s' did not stop within 10 s; "
                "it may still be running. This is likely caused by a coroutine "
                "that ignores CancelledError.",
                self._thread.name,
            )
        self._loop.close()


class _SyncNamespaceProxy:
    """Wraps an async sub-client so every async method becomes a blocking call."""

    def __init__(self, async_ns: Any, loop_thread: _LoopThread) -> None:
        self._ns = async_ns
        self._loop_thread = loop_thread

    def __getattr__(self, name: str) -> Any:
        value = getattr(self._ns, name)
        if inspect.iscoroutinefunction(value):
            def wrapper(*args: Any, **kwargs: Any) -> Any:
                return self._loop_thread.run(value(*args, **kwargs))
            wrapper.__name__ = name
            wrapper.__doc__ = getattr(value, "__doc__", None)
            return wrapper
        # Nested namespace (e.g. client.evm.prices) — wrap recursively.
        return _SyncNamespaceProxy(value, self._loop_thread)


class _SyncEvmClient:
    def __init__(self, async_evm: Any, loop_thread: _LoopThread) -> None:
        self.primitives = _SyncNamespaceProxy(async_evm.primitives, loop_thread)
        self.entities = _SyncNamespaceProxy(async_evm.entities, loop_thread)
        self.reserves = _SyncNamespaceProxy(async_evm.reserves, loop_thread)
        self.swaps = _SyncNamespaceProxy(async_evm.swaps, loop_thread)
        self.yields = _SyncNamespaceProxy(async_evm.yields, loop_thread)
        self.prices = _SyncNamespaceProxy(async_evm.prices, loop_thread)
        self.lineage = _SyncNamespaceProxy(async_evm.lineage, loop_thread)
        self.verification = _SyncNamespaceProxy(async_evm.verification, loop_thread)
        self.transfers = _SyncNamespaceProxy(async_evm.transfers, loop_thread)
        self.tvl = _SyncNamespaceProxy(async_evm.tvl, loop_thread)


class SyncBlockDbClient:
    """Fully synchronous facade over :class:`~blockdb.BlockDbClient`.

    Internally owns a persistent background event loop (one per instance) so
    that connection pooling and token caching work correctly across calls.
    Each method call blocks the calling thread until the result is available.

    .. code-block:: python

        with SyncBlockDbClient(client_id="...", client_secret="...") as client:
            page = client.evm.primitives.get_blocks(
                {"chain_id": 1, "from_block": 20_000_000, "to_block": 20_000_100}
            )

    For high-concurrency workloads prefer :class:`~blockdb.BlockDbClient` with
    ``asyncio`` — the sync wrapper adds per-call thread-synchronisation overhead.
    """

    def __init__(
        self,
        client_id: str = "",
        client_secret: str = "",
        *,
        config: ClientConfig | None = None,
    ) -> None:
        self._loop_thread = _LoopThread()
        # Create the async client inside the background loop so all its
        # internal asyncio primitives (locks, semaphores) belong to that loop.
        self._async_client: BlockDbClient = self._loop_thread.run(
            self._create_client(client_id, client_secret, config)
        )
        self.evm = _SyncEvmClient(self._async_client.evm, self._loop_thread)

    @staticmethod
    async def _create_client(
        client_id: str,
        client_secret: str,
        config: ClientConfig | None,
    ) -> BlockDbClient:
        return BlockDbClient(client_id, client_secret, config=config)

    def close(self) -> None:
        """Close the underlying HTTP client and stop the background loop."""
        self._loop_thread.run(self._async_client.aclose())
        self._loop_thread.stop()

    def __enter__(self) -> "SyncBlockDbClient":
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()
