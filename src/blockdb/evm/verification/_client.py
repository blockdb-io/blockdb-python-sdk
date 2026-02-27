from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ..._pagination import PagedResponse
from .._models import ResponseMeta
from ._models import (
    VerificationResult,
    VerifyLogsBloomRequest,
    VerifyReceiptRootRequest,
)

if TYPE_CHECKING:
    from ..._transport import AsyncTransport


class VerificationClient:
    """Typed client for ``POST /evm/verify/*`` endpoints."""

    def __init__(self, transport: "AsyncTransport") -> None:
        self._transport = transport

    async def verify_receipt_root(
        self,
        request: VerifyReceiptRootRequest | dict[str, Any],
    ) -> PagedResponse[VerificationResult]:
        """Recompute and compare canonical receipt trie roots.

        ``POST /evm/verify/receipt-root``
        """
        body = request.to_dict() if isinstance(request, VerifyReceiptRootRequest) else request
        raw = await self._transport.post("/evm/verify/receipt-root", body)
        meta = ResponseMeta.from_dict(raw.get("meta", {}))
        data = [VerificationResult.from_dict(r) for r in raw.get("data", [])]
        return PagedResponse(
            meta=meta.__dict__,
            data=data,
            cursor=raw.get("cursor"),
            count=raw.get("count", len(data)),
        )

    async def verify_logs_bloom(
        self,
        request: VerifyLogsBloomRequest | dict[str, Any],
    ) -> PagedResponse[VerificationResult]:
        """Recompute and compare the logs bloom filter.

        ``POST /evm/verify/logs-bloom``
        """
        body = request.to_dict() if isinstance(request, VerifyLogsBloomRequest) else request
        raw = await self._transport.post("/evm/verify/logs-bloom", body)
        meta = ResponseMeta.from_dict(raw.get("meta", {}))
        data = [VerificationResult.from_dict(r) for r in raw.get("data", [])]
        return PagedResponse(
            meta=meta.__dict__,
            data=data,
            cursor=raw.get("cursor"),
            count=raw.get("count", len(data)),
        )
