"""Client for entity endpoints: tokens, pools, fee-terms."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ..._pagination import PagedResponse
from .._models import ResponseMeta
from ._models import (
    FeeTerm,
    FeeTermsRequest,
    Pool,
    PoolsRequest,
    TokenErc1155,
    TokenErc20,
    TokenErc721,
    TokensErc1155Request,
    TokensErc20Request,
    TokensErc721Request,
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


class EntitiesClient:
    """Typed client for the BlockDB EVM Entities endpoints.

    Covers tokens (ERC-20/721/1155), AMM pools, and fee terms.
    """

    def __init__(self, transport: "AsyncTransport") -> None:
        self._transport = transport

    async def get_tokens_erc20(
        self,
        request: TokensErc20Request | dict[str, Any],
    ) -> PagedResponse[TokenErc20]:
        """ERC-20 token registry.

        ``POST /evm/tokens/erc20``
        """
        body = request.to_dict() if isinstance(request, TokensErc20Request) else request
        raw = await self._transport.post("/evm/tokens/erc20", body)
        return _build_page(raw, TokenErc20.from_dict)

    async def get_tokens_erc721(
        self,
        request: TokensErc721Request | dict[str, Any],
    ) -> PagedResponse[TokenErc721]:
        """ERC-721 (NFT) token registry.

        ``POST /evm/tokens/erc721``
        """
        body = request.to_dict() if isinstance(request, TokensErc721Request) else request
        raw = await self._transport.post("/evm/tokens/erc721", body)
        return _build_page(raw, TokenErc721.from_dict)

    async def get_tokens_erc1155(
        self,
        request: TokensErc1155Request | dict[str, Any],
    ) -> PagedResponse[TokenErc1155]:
        """ERC-1155 multi-token registry.

        ``POST /evm/tokens/erc1155``
        """
        body = request.to_dict() if isinstance(request, TokensErc1155Request) else request
        raw = await self._transport.post("/evm/tokens/erc1155", body)
        return _build_page(raw, TokenErc1155.from_dict)

    async def get_pools(
        self,
        request: PoolsRequest | dict[str, Any],
    ) -> PagedResponse[Pool]:
        """AMM pool registry.

        ``POST /evm/pools``
        """
        body = request.to_dict() if isinstance(request, PoolsRequest) else request
        raw = await self._transport.post("/evm/pools", body)
        return _build_page(raw, Pool.from_dict)

    async def get_fee_terms(
        self,
        request: FeeTermsRequest | dict[str, Any],
    ) -> PagedResponse[FeeTerm]:
        """Pool fee configuration (absolute fee fractions).

        ``POST /evm/pools/fee-terms``
        """
        body = request.to_dict() if isinstance(request, FeeTermsRequest) else request
        raw = await self._transport.post("/evm/pools/fee-terms", body)
        return _build_page(raw, FeeTerm.from_dict)
