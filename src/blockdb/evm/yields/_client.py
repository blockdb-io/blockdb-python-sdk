from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ..._pagination import PagedResponse
from .._models import ResponseMeta
from ._models import Yield, YieldsRangesRequest, YieldsRequest, YieldRange

if TYPE_CHECKING:
    from ..._transport import AsyncTransport


class YieldsClient:
    """Typed client for ``POST /evm/yields`` and ``POST /evm/yields/ranges``."""

    def __init__(self, transport: "AsyncTransport") -> None:
        self._transport = transport

    async def get_yields(
        self,
        request: YieldsRequest | dict[str, Any],
    ) -> PagedResponse[Yield]:
        """Rolling yield / ROI predictions.

        ``POST /evm/yields``
        """
        body = request.to_dict() if isinstance(request, YieldsRequest) else request
        raw = await self._transport.post("/evm/yields", body)
        meta = ResponseMeta.from_dict(raw.get("meta", {}))
        data = [Yield.from_dict(r) for r in raw.get("data", [])]
        return PagedResponse(
            meta=meta.__dict__,
            data=data,
            cursor=raw.get("cursor"),
            count=raw.get("count", len(data)),
        )

    async def get_yields_ranges(
        self,
        request: YieldsRangesRequest | dict[str, Any],
    ) -> PagedResponse[YieldRange]:
        """Yield ranges for concentrated liquidity positions.

        ``POST /evm/yields/ranges``
        """
        body = request.to_dict() if isinstance(request, YieldsRangesRequest) else request
        raw = await self._transport.post("/evm/yields/ranges", body)
        meta = ResponseMeta.from_dict(raw.get("meta", {}))
        data = [YieldRange.from_dict(r) for r in raw.get("data", [])]
        return PagedResponse(
            meta=meta.__dict__,
            data=data,
            cursor=raw.get("cursor"),
            count=raw.get("count", len(data)),
        )
