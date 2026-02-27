from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ..._pagination import PagedResponse
from .._models import ResponseMeta
from ._models import SwapFee, SwapFeesRequest

if TYPE_CHECKING:
    from ..._transport import AsyncTransport


class SwapsClient:
    """Typed client for ``POST /evm/swaps/fees``."""

    def __init__(self, transport: "AsyncTransport") -> None:
        self._transport = transport

    async def get_swap_fees(
        self,
        request: SwapFeesRequest | dict[str, Any],
    ) -> PagedResponse[SwapFee]:
        """Per-swap fee accounting.

        ``POST /evm/swaps/fees``
        """
        body = request.to_dict() if isinstance(request, SwapFeesRequest) else request
        raw = await self._transport.post("/evm/swaps/fees", body)
        meta = ResponseMeta.from_dict(raw.get("meta", {}))
        data = [SwapFee.from_dict(r) for r in raw.get("data", [])]
        return PagedResponse(
            meta=meta.__dict__,
            data=data,
            cursor=raw.get("cursor"),
            count=raw.get("count", len(data)),
        )
