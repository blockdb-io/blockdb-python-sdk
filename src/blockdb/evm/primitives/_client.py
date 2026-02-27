"""Client for POST /evm/raw/* endpoints (Primitives category)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ..._pagination import PagedResponse
from .._models import ResponseMeta
from ._models import (
    Block,
    BlocksRequest,
    BlocksSummaryRequest,
    BlockSummary,
    Contract,
    ContractsRequest,
    FunctionResult,
    FunctionResultsRequest,
    Log,
    LogsRequest,
    Transaction,
    TransactionsRequest,
)

if TYPE_CHECKING:
    from ..._transport import AsyncTransport


def _build_page(raw: dict[str, Any], item_factory) -> PagedResponse:
    meta = ResponseMeta.from_dict(raw.get("meta", {}))
    data = [item_factory(r) for r in raw.get("data", [])]
    return PagedResponse(
        meta=meta.__dict__,
        data=data,
        cursor=raw.get("cursor"),
        count=raw.get("count", len(data)),
    )


class PrimitivesClient:
    """Typed client for the BlockDB EVM Primitives endpoints.

    Exposes every ``POST /evm/raw/*`` endpoint as an async method returning
    a :class:`~blockdb._pagination.PagedResponse`.

    Obtain an instance through :attr:`BlockDbClient.evm.primitives` rather
    than constructing directly.
    """

    def __init__(self, transport: "AsyncTransport") -> None:
        self._transport = transport

    # ------------------------------------------------------------------ #
    # Blocks
    # ------------------------------------------------------------------ #

    async def get_blocks(
        self,
        request: BlocksRequest | dict[str, Any],
    ) -> PagedResponse[Block]:
        """Retrieve canonical EVM blocks.

        ``POST /evm/raw/blocks``

        Args:
            request: A :class:`~._models.BlocksRequest` or equivalent dict.

        Returns:
            A page of :class:`~._models.Block` records.
        """
        body = request.to_dict() if isinstance(request, BlocksRequest) else request
        raw = await self._transport.post("/evm/raw/blocks", body)
        return _build_page(raw, Block.from_dict)

    async def get_blocks_summary(
        self,
        request: BlocksSummaryRequest | dict[str, Any],
    ) -> PagedResponse[BlockSummary]:
        """Retrieve aggregated block statistics.

        ``POST /evm/raw/blocks/summary``
        """
        body = request.to_dict() if isinstance(request, BlocksSummaryRequest) else request
        raw = await self._transport.post("/evm/raw/blocks/summary", body)
        return _build_page(raw, BlockSummary.from_dict)

    # ------------------------------------------------------------------ #
    # Transactions
    # ------------------------------------------------------------------ #

    async def get_transactions(
        self,
        request: TransactionsRequest | dict[str, Any],
    ) -> PagedResponse[Transaction]:
        """Retrieve canonical EVM transactions.

        ``POST /evm/raw/transactions``
        """
        body = request.to_dict() if isinstance(request, TransactionsRequest) else request
        raw = await self._transport.post("/evm/raw/transactions", body)
        return _build_page(raw, Transaction.from_dict)

    # ------------------------------------------------------------------ #
    # Logs
    # ------------------------------------------------------------------ #

    async def get_logs(
        self,
        request: LogsRequest | dict[str, Any],
    ) -> PagedResponse[Log]:
        """Retrieve raw EVM event logs.

        ``POST /evm/raw/logs``
        """
        body = request.to_dict() if isinstance(request, LogsRequest) else request
        raw = await self._transport.post("/evm/raw/logs", body)
        return _build_page(raw, Log.from_dict)

    # ------------------------------------------------------------------ #
    # Contracts
    # ------------------------------------------------------------------ #

    async def get_contracts(
        self,
        request: ContractsRequest | dict[str, Any],
    ) -> PagedResponse[Contract]:
        """Retrieve smart contract deployment metadata.

        ``POST /evm/raw/contracts``
        """
        body = request.to_dict() if isinstance(request, ContractsRequest) else request
        raw = await self._transport.post("/evm/raw/contracts", body)
        return _build_page(raw, Contract.from_dict)

    # ------------------------------------------------------------------ #
    # Function results
    # ------------------------------------------------------------------ #

    async def get_function_results(
        self,
        request: FunctionResultsRequest | dict[str, Any],
    ) -> PagedResponse[FunctionResult]:
        """Retrieve cached on-chain function call return values.

        ``POST /evm/raw/function-results``
        """
        body = request.to_dict() if isinstance(request, FunctionResultsRequest) else request
        raw = await self._transport.post("/evm/raw/function-results", body)
        return _build_page(raw, FunctionResult.from_dict)
