"""Client for all POST /evm/prices/spot/* endpoints."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ..._pagination import PagedResponse
from .._models import ResponseMeta
from ._models import (
    DepthSnapshot,
    FiatOhlcRequest,
    FiatVwapRequest,
    ImpactGridEntry,
    LwapWindow,
    OhlcCandle,
    PricesDepthRequest,
    PricesImpactGridRequest,
    PricesLwapRequest,
    PricesOhlcRequest,
    PricesPrintsRequest,
    PricesVwapRequest,
    SwapPrint,
    VwapWindow,
)

if TYPE_CHECKING:
    from ..._transport import AsyncTransport


def _page(raw: dict[str, Any], factory) -> PagedResponse:
    meta_raw = raw.get("meta", {})
    meta = ResponseMeta.from_dict(meta_raw)
    data = [factory(r) for r in raw.get("data", [])]
    return PagedResponse(
        meta={
            **meta.__dict__,
            "base_token_address": raw.get("base_token_address"),
            "quote_token_address": raw.get("quote_token_address"),
        },
        data=data,
        cursor=raw.get("cursor"),
        count=raw.get("count", len(data)),
    )


class PricesClient:
    """Typed client for BlockDB spot price endpoints.

    Covers:
    - Crypto-denominated: OHLC, VWAP, LWAP, Depth, Prints, Impact Grid
    - Fiat-denominated: OHLC, VWAP
    """

    def __init__(self, transport: "AsyncTransport") -> None:
        self._transport = transport

    # ------------------------------------------------------------------ #
    # Crypto prices
    # ------------------------------------------------------------------ #

    async def get_crypto_ohlc(
        self,
        request: PricesOhlcRequest | dict[str, Any],
    ) -> PagedResponse[OhlcCandle]:
        """OHLC candles (crypto/crypto pair).

        ``POST /evm/prices/spot/crypto/ohlc``
        """
        body = request.to_dict() if isinstance(request, PricesOhlcRequest) else request
        raw = await self._transport.post("/evm/prices/spot/crypto/ohlc", body)
        return _page(raw, OhlcCandle.from_dict)

    async def get_crypto_vwap(
        self,
        request: PricesVwapRequest | dict[str, Any],
    ) -> PagedResponse[VwapWindow]:
        """VWAP windows (crypto/crypto pair).

        ``POST /evm/prices/spot/crypto/vwap``
        """
        body = request.to_dict() if isinstance(request, PricesVwapRequest) else request
        raw = await self._transport.post("/evm/prices/spot/crypto/vwap", body)
        return _page(raw, VwapWindow.from_dict)

    async def get_crypto_lwap(
        self,
        request: PricesLwapRequest | dict[str, Any],
    ) -> PagedResponse[LwapWindow]:
        """LWAP windows (crypto/crypto pair).

        ``POST /evm/prices/spot/crypto/lwap``
        """
        body = request.to_dict() if isinstance(request, PricesLwapRequest) else request
        raw = await self._transport.post("/evm/prices/spot/crypto/lwap", body)
        return _page(raw, LwapWindow.from_dict)

    async def get_crypto_depth(
        self,
        request: PricesDepthRequest | dict[str, Any],
    ) -> PagedResponse[DepthSnapshot]:
        """Depth curves for spot pairs.

        ``POST /evm/prices/spot/crypto/depth``
        """
        body = request.to_dict() if isinstance(request, PricesDepthRequest) else request
        raw = await self._transport.post("/evm/prices/spot/crypto/depth", body)
        return _page(raw, DepthSnapshot.from_dict)

    async def get_crypto_prints(
        self,
        request: PricesPrintsRequest | dict[str, Any],
    ) -> PagedResponse[SwapPrint]:
        """Executed swap prints (tick trades).

        ``POST /evm/prices/spot/crypto/prints``
        """
        body = request.to_dict() if isinstance(request, PricesPrintsRequest) else request
        raw = await self._transport.post("/evm/prices/spot/crypto/prints", body)
        return _page(raw, SwapPrint.from_dict)

    async def get_crypto_impact_grid(
        self,
        request: PricesImpactGridRequest | dict[str, Any],
    ) -> PagedResponse[ImpactGridEntry]:
        """Price impact grid over notional sizes.

        ``POST /evm/prices/spot/crypto/impact-grid``
        """
        body = request.to_dict() if isinstance(request, PricesImpactGridRequest) else request
        raw = await self._transport.post("/evm/prices/spot/crypto/impact-grid", body)
        return _page(raw, ImpactGridEntry.from_dict)

    # ------------------------------------------------------------------ #
    # Fiat prices
    # ------------------------------------------------------------------ #

    async def get_fiat_ohlc(
        self,
        request: FiatOhlcRequest | dict[str, Any],
    ) -> PagedResponse[OhlcCandle]:
        """OHLC candles denominated in fiat (e.g. USD).

        ``POST /evm/prices/spot/fiat/ohlc``
        """
        body = request.to_dict() if isinstance(request, FiatOhlcRequest) else request
        raw = await self._transport.post("/evm/prices/spot/fiat/ohlc", body)
        return _page(raw, OhlcCandle.from_dict)

    async def get_fiat_vwap(
        self,
        request: FiatVwapRequest | dict[str, Any],
    ) -> PagedResponse[VwapWindow]:
        """VWAP denominated in fiat (e.g. USD).

        ``POST /evm/prices/spot/fiat/vwap``
        """
        body = request.to_dict() if isinstance(request, FiatVwapRequest) else request
        raw = await self._transport.post("/evm/prices/spot/fiat/vwap", body)
        return _page(raw, VwapWindow.from_dict)
