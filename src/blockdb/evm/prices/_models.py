"""Models for POST /evm/prices/spot/* endpoints."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..._errors import DeserializationError
from .._models import _RequestMixin


# ============================================================================
# Shared request base for token-pair price endpoints
# ============================================================================


@dataclass
class _TokenPairRangeRequest(_RequestMixin):
    """Internal base carrying the common fields for price endpoints."""

    chain_id: int
    base_token_address: str
    quote_token_address: str
    from_block: int | None = None
    to_block: int | None = None
    from_timestamp: str | None = None
    to_timestamp: str | None = None
    exchange_ids: list[int] | None = None
    pool_uids: list[str] | None = None
    limit: int = 250
    cursor: str | None = None

    def _base_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v is not None}


# ============================================================================
# Crypto price request models
# ============================================================================


@dataclass
class PricesOhlcRequest(_TokenPairRangeRequest):
    """Request body for ``POST /evm/prices/spot/crypto/ohlc``."""

    aggregation_interval: str = "1m"
    aggregation_timezone: str = "UTC"

    def to_dict(self) -> dict[str, Any]:
        d = self._base_dict()
        d.setdefault("aggregation_interval", self.aggregation_interval)
        d.setdefault("aggregation_timezone", self.aggregation_timezone)
        return d


@dataclass
class PricesVwapRequest(_TokenPairRangeRequest):
    """Request body for ``POST /evm/prices/spot/crypto/vwap``."""

    aggregation_interval: str = "1m"
    aggregation_timezone: str = "UTC"

    def to_dict(self) -> dict[str, Any]:
        d = self._base_dict()
        d.setdefault("aggregation_interval", self.aggregation_interval)
        d.setdefault("aggregation_timezone", self.aggregation_timezone)
        return d


@dataclass
class PricesLwapRequest(_TokenPairRangeRequest):
    """Request body for ``POST /evm/prices/spot/crypto/lwap``."""

    aggregation_interval: str = "1m"
    aggregation_timezone: str = "UTC"

    def to_dict(self) -> dict[str, Any]:
        d = self._base_dict()
        d.setdefault("aggregation_interval", self.aggregation_interval)
        d.setdefault("aggregation_timezone", self.aggregation_timezone)
        return d


@dataclass
class PricesDepthRequest(_TokenPairRangeRequest):
    """Request body for ``POST /evm/prices/spot/crypto/depth``."""

    def to_dict(self) -> dict[str, Any]:
        return self._base_dict()


@dataclass
class PricesPrintsRequest(_TokenPairRangeRequest):
    """Request body for ``POST /evm/prices/spot/crypto/prints``."""

    def to_dict(self) -> dict[str, Any]:
        return self._base_dict()


@dataclass
class PricesImpactGridRequest(_TokenPairRangeRequest):
    """Request body for ``POST /evm/prices/spot/crypto/impact-grid``."""

    def to_dict(self) -> dict[str, Any]:
        return self._base_dict()


# ============================================================================
# Fiat price request models
# ============================================================================


@dataclass
class FiatOhlcRequest:
    """Request body for ``POST /evm/prices/spot/fiat/ohlc``."""

    chain_id: int
    base_token_address: str
    quote_currency: str  # e.g. "USD", "EUR"
    from_block: int | None = None
    to_block: int | None = None
    from_timestamp: str | None = None
    to_timestamp: str | None = None
    aggregation_interval: str = "1m"
    aggregation_timezone: str = "UTC"
    exchange_ids: list[int] | None = None
    pool_uids: list[str] | None = None
    limit: int = 250
    cursor: str | None = None

    def to_dict(self) -> dict[str, Any]:
        d = {k: v for k, v in self.__dict__.items() if v is not None}
        d.setdefault("aggregation_interval", self.aggregation_interval)
        d.setdefault("aggregation_timezone", self.aggregation_timezone)
        return d


@dataclass
class FiatVwapRequest:
    """Request body for ``POST /evm/prices/spot/fiat/vwap``."""

    chain_id: int
    base_token_address: str
    quote_currency: str
    from_block: int | None = None
    to_block: int | None = None
    from_timestamp: str | None = None
    to_timestamp: str | None = None
    aggregation_interval: str = "1m"
    aggregation_timezone: str = "UTC"
    exchange_ids: list[int] | None = None
    pool_uids: list[str] | None = None
    limit: int = 250
    cursor: str | None = None

    def to_dict(self) -> dict[str, Any]:
        d = {k: v for k, v in self.__dict__.items() if v is not None}
        d.setdefault("aggregation_interval", self.aggregation_interval)
        d.setdefault("aggregation_timezone", self.aggregation_timezone)
        return d


# ============================================================================
# Response data models
# ============================================================================


@dataclass
class OhlcCandle:
    """Single OHLC candle."""

    candle_start: str
    candle_end: str
    open: str
    high: str
    low: str
    close: str
    volume: str | None = None
    trade_count: int | None = None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "OhlcCandle":
        try:
            return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
        except TypeError as exc:
            raise DeserializationError(
                f"Cannot deserialize OhlcCandle from API response: {exc}",
                details={"received_keys": list(d.keys())},
            ) from exc


@dataclass
class VwapWindow:
    """Single VWAP aggregation window."""

    window_start: str
    window_end: str
    vwap: str
    volume: str | None = None
    trade_count: int | None = None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "VwapWindow":
        try:
            return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
        except TypeError as exc:
            raise DeserializationError(
                f"Cannot deserialize VwapWindow from API response: {exc}",
                details={"received_keys": list(d.keys())},
            ) from exc


@dataclass
class LwapWindow:
    """Single LWAP aggregation window."""

    window_start: str
    window_end: str
    lwap: str
    liquidity: str | None = None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "LwapWindow":
        try:
            return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
        except TypeError as exc:
            raise DeserializationError(
                f"Cannot deserialize LwapWindow from API response: {exc}",
                details={"received_keys": list(d.keys())},
            ) from exc


@dataclass
class DepthLevel:
    """Single depth curve entry."""

    price: str
    cumulative_volume: str

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "DepthLevel":
        try:
            return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
        except TypeError as exc:
            raise DeserializationError(
                f"Cannot deserialize DepthLevel from API response: {exc}",
                details={"received_keys": list(d.keys())},
            ) from exc


@dataclass
class DepthSnapshot:
    """Depth curve snapshot at a block height."""

    block_number: int
    block_time: str
    bids: list[DepthLevel] = field(default_factory=list)
    asks: list[DepthLevel] = field(default_factory=list)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "DepthSnapshot":
        try:
            bids = [DepthLevel.from_dict(b) for b in d.get("bids", [])]
            asks = [DepthLevel.from_dict(a) for a in d.get("asks", [])]
            return cls(
                block_number=d.get("block_number", 0),
                block_time=d.get("block_time", ""),
                bids=bids,
                asks=asks,
            )
        except (TypeError, KeyError) as exc:
            raise DeserializationError(
                f"Cannot deserialize DepthSnapshot from API response: {exc}",
                details={"received_keys": list(d.keys())},
            ) from exc


@dataclass
class SwapPrint:
    """Executed swap print (tick trade)."""

    block_number: int
    block_time: str
    tx_hash: str
    log_index: int
    pool_uid: str | None
    price: str
    amount_base: str
    amount_quote: str
    side: str | None  # "buy" | "sell"

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "SwapPrint":
        try:
            return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
        except TypeError as exc:
            raise DeserializationError(
                f"Cannot deserialize SwapPrint from API response: {exc}",
                details={"received_keys": list(d.keys())},
            ) from exc


@dataclass
class ImpactGridEntry:
    """Price impact at a specific notional size."""

    notional_usd: str
    price_impact_bps: str

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "ImpactGridEntry":
        try:
            return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
        except TypeError as exc:
            raise DeserializationError(
                f"Cannot deserialize ImpactGridEntry from API response: {exc}",
                details={"received_keys": list(d.keys())},
            ) from exc
