"""Models for POST /evm/reserves."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..._errors import DeserializationError
from .._models import _RequestMixin


@dataclass
class ReservesRequest(_RequestMixin):
    chain_id: int
    from_block: int | None = None
    to_block: int | None = None
    from_timestamp: str | None = None
    to_timestamp: str | None = None
    exchange_ids: list[int] | None = None
    pool_uids: list[str] | None = None
    pool_addresses: list[str] | None = None
    pool_ids: list[str] | None = None
    pool_type_ids: list[int] | None = None
    limit: int = 250
    cursor: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v is not None}


@dataclass
class ReserveToken:
    token_address: str
    reserve: str  # wei string for precision
    reserve_decimals: int | None = None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "ReserveToken":
        try:
            return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
        except TypeError as exc:
            raise DeserializationError(
                f"Cannot deserialize ReserveToken from API response: {exc}",
                details={"received_keys": list(d.keys())},
            ) from exc


@dataclass
class Reserve:
    """Normalized AMM pool reserve snapshot."""

    chain_id: int
    pool_uid: str
    pool_address: str | None
    block_number: int
    block_time: str
    tokens: list[ReserveToken] = field(default_factory=list)
    _tracing_id: str = ""
    _created_at: str | None = None
    _updated_at: str | None = None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Reserve":
        try:
            tokens = [ReserveToken.from_dict(t) for t in d.get("tokens", [])]
            fields = {k: v for k, v in d.items() if k != "tokens" and k in cls.__dataclass_fields__}
            return cls(**fields, tokens=tokens)
        except (TypeError, KeyError) as exc:
            raise DeserializationError(
                f"Cannot deserialize Reserve from API response: {exc}",
                details={"received_keys": list(d.keys())},
            ) from exc
