"""Models for POST /evm/yields and /evm/yields/ranges."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..._errors import DeserializationError
from .._models import _RequestMixin


@dataclass
class YieldsRequest(_RequestMixin):
    chain_id: int
    from_block: int | None = None
    to_block: int | None = None
    from_timestamp: str | None = None
    to_timestamp: str | None = None
    pool_uids: list[str] | None = None
    pool_addresses: list[str] | None = None
    exchange_ids: list[int] | None = None
    limit: int = 250
    cursor: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v is not None}


@dataclass
class YieldsRangesRequest(_RequestMixin):
    chain_id: int
    from_block: int | None = None
    to_block: int | None = None
    from_timestamp: str | None = None
    to_timestamp: str | None = None
    pool_uids: list[str] | None = None
    pool_addresses: list[str] | None = None
    exchange_ids: list[int] | None = None
    limit: int = 250
    cursor: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v is not None}


@dataclass
class Yield:
    """Rolling yield / ROI prediction record."""

    chain_id: int
    pool_uid: str
    pool_address: str | None
    block_number: int
    block_time: str
    apr_1d: str | None = None
    apr_7d: str | None = None
    apr_30d: str | None = None
    _tracing_id: str = ""
    _created_at: str | None = None
    _updated_at: str | None = None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Yield":
        try:
            return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
        except TypeError as exc:
            raise DeserializationError(
                f"Cannot deserialize Yield from API response: {exc}",
                details={"received_keys": list(d.keys())},
            ) from exc


@dataclass
class YieldRange:
    """Yield range record."""

    chain_id: int
    pool_uid: str
    pool_address: str | None
    block_number: int
    block_time: str
    tick_lower: int | None = None
    tick_upper: int | None = None
    apr: str | None = None
    _tracing_id: str = ""
    _created_at: str | None = None
    _updated_at: str | None = None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "YieldRange":
        try:
            return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
        except TypeError as exc:
            raise DeserializationError(
                f"Cannot deserialize YieldRange from API response: {exc}",
                details={"received_keys": list(d.keys())},
            ) from exc
