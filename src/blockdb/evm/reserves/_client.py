from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ..._pagination import PagedResponse
from .._models import ResponseMeta
from ._models import Reserve, ReservesRequest

if TYPE_CHECKING:
    from ..._transport import AsyncTransport


class ReservesClient:
    """Typed client for ``POST /evm/reserves``."""

    def __init__(self, transport: "AsyncTransport") -> None:
        self._transport = transport

    async def get_reserves(
        self,
        request: ReservesRequest | dict[str, Any],
    ) -> PagedResponse[Reserve]:
        """Retrieve AMM pool reserve snapshots.

        ``POST /evm/reserves``
        """
        body = request.to_dict() if isinstance(request, ReservesRequest) else request
        raw = await self._transport.post("/evm/reserves", body)
        meta = ResponseMeta.from_dict(raw.get("meta", {}))
        data = [Reserve.from_dict(r) for r in raw.get("data", [])]
        return PagedResponse(
            meta=meta.__dict__,
            data=data,
            cursor=raw.get("cursor"),
            count=raw.get("count", len(data)),
        )
