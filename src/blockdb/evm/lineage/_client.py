from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ._models import (
    LineageGenesisRequest,
    LineageParentsRequest,
    LineageParentsResponse,
    LineageRecordRequest,
    LineageResponse,
)

if TYPE_CHECKING:
    from ..._transport import AsyncTransport


class LineageClient:
    """Typed client for ``POST /evm/lineage/*`` endpoints."""

    def __init__(self, transport: "AsyncTransport") -> None:
        self._transport = transport

    async def get_record(
        self,
        request: LineageRecordRequest | dict[str, Any],
    ) -> LineageResponse:
        """Fetch a canonical record by tracing identifier.

        ``POST /evm/lineage/record``
        """
        body = request.to_dict() if isinstance(request, LineageRecordRequest) else request
        raw = await self._transport.post("/evm/lineage/record", body)
        return LineageResponse.from_dict(raw)

    async def get_genesis(
        self,
        request: LineageGenesisRequest | dict[str, Any],
    ) -> LineageResponse:
        """Fetch genesis artifacts for a record.

        ``POST /evm/lineage/genesis``
        """
        body = request.to_dict() if isinstance(request, LineageGenesisRequest) else request
        raw = await self._transport.post("/evm/lineage/genesis", body)
        return LineageResponse.from_dict(raw)

    async def get_parents(
        self,
        request: LineageParentsRequest | dict[str, Any],
    ) -> LineageParentsResponse:
        """Traverse upstream parent records.

        ``POST /evm/lineage/parents``
        """
        body = request.to_dict() if isinstance(request, LineageParentsRequest) else request
        raw = await self._transport.post("/evm/lineage/parents", body)
        return LineageParentsResponse.from_dict(raw)
