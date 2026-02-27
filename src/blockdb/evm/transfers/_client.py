from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ..._pagination import PagedResponse
from .._models import ResponseMeta
from ._models import TokenTransfer, TokenTransfersRequest

if TYPE_CHECKING:
    from ..._transport import AsyncTransport


class TransfersClient:
    """Typed client for ``POST /evm/transfers/token-transfers``."""

    def __init__(self, transport: "AsyncTransport") -> None:
        self._transport = transport

    async def get_token_transfers(
        self,
        request: TokenTransfersRequest | dict[str, Any],
    ) -> PagedResponse[TokenTransfer]:
        """ERC-20/721/1155 token transfer events.

        ``POST /evm/transfers/token-transfers``
        """
        body = request.to_dict() if isinstance(request, TokenTransfersRequest) else request
        raw = await self._transport.post("/evm/transfers/token-transfers", body)
        meta = ResponseMeta.from_dict(raw.get("meta", {}))
        data = [TokenTransfer.from_dict(r) for r in raw.get("data", [])]
        return PagedResponse(
            meta=meta.__dict__,
            data=data,
            cursor=raw.get("cursor"),
            count=raw.get("count", len(data)),
        )
