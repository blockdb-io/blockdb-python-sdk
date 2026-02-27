from __future__ import annotations

from dataclasses import dataclass
from typing import Any, AsyncIterator, Callable, Coroutine, Generic, TypeVar

T = TypeVar("T")


@dataclass
class PagedResponse(Generic[T]):
    """A single page returned by a BlockDB list endpoint.

    Attributes:
        meta:   Request metadata echoed from the server.
        data:   Records for this page.
        cursor: Opaque token to pass as ``cursor`` in the next request,
                or ``None`` when this is the last page.
        count:  Number of records in ``data``.
    """

    meta: dict[str, Any]
    data: list[T]
    cursor: str | None
    count: int

    @property
    def has_more(self) -> bool:
        """``True`` when a subsequent page is available."""
        return self.cursor is not None


async def async_pages(
    fetch: Callable[..., Coroutine[Any, Any, "PagedResponse[T]"]],
    request: dict[str, Any],
    *,
    max_pages: int | None = None,
) -> AsyncIterator["PagedResponse[T]"]:
    """Async generator that yields successive :class:`PagedResponse` objects.

    Args:
        fetch:     Async function that accepts a dict request body and returns
                   a :class:`PagedResponse`.  Typically a bound method from an
                   endpoint client (e.g. ``client.evm.primitives.blocks``).
        request:   Initial request body dict.  The ``cursor`` key is managed
                   automatically; all other keys are forwarded unchanged.
        max_pages: Stop after this many pages (``None`` = no limit).

    Example::

        pages = async_pages(client.evm.primitives.get_blocks, {"chain_id": 1, "from_block": 0, "to_block": 100})
        async for page in pages:
            process(page.data)
    """
    current_request = dict(request)
    pages_yielded = 0

    while True:
        page: PagedResponse[T] = await fetch(current_request)
        yield page
        pages_yielded += 1

        if not page.has_more:
            break
        if max_pages is not None and pages_yielded >= max_pages:
            break

        current_request = {**current_request, "cursor": page.cursor}
