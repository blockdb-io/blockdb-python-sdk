from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ..._pagination import PagedResponse
from .._models import ResponseMeta
from ._models import TvlSnapshot, TvlUsdRequest

if TYPE_CHECKING:
    from ..._transport import AsyncTransport


class TvlClient:
    """Typed client for ``POST /evm/tvl/tvl-usd``."""

    def __init__(self, transport: "AsyncTransport") -> None:
        self._transport = transport

    async def get_tvl_usd(
        self,
        request: TvlUsdRequest | dict[str, Any],
    ) -> PagedResponse[TvlSnapshot]:
        """Pool TVL snapshots denominated in USD.

        ``POST /evm/tvl/tvl-usd``
        """
        body = request.to_dict() if isinstance(request, TvlUsdRequest) else request
        raw = await self._transport.post("/evm/tvl/tvl-usd", body)
        meta = ResponseMeta.from_dict(raw.get("meta", {}))
        data = [TvlSnapshot.from_dict(r) for r in raw.get("data", [])]
        return PagedResponse(
            meta=meta.__dict__,
            data=data,
            cursor=raw.get("cursor"),
            count=raw.get("count", len(data)),
        )
