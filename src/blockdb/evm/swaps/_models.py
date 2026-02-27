"""Models for POST /evm/swaps/fees."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..._errors import DeserializationError
from .._models import _RequestMixin


@dataclass
class SwapFeesRequest(_RequestMixin):
    chain_id: int
    from_block: int | None = None
    to_block: int | None = None
    from_timestamp: str | None = None
    to_timestamp: str | None = None
    exchange_ids: list[int] | None = None
    pool_uids: list[str] | None = None
    pool_addresses: list[str] | None = None
    limit: int = 250
    cursor: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v is not None}


@dataclass
class SwapFee:
    """Per-swap fee accounting record."""

    chain_id: int
    pool_uid: str
    pool_address: str | None
    block_number: int
    block_time: str
    tx_hash: str
    log_index: int
    fee_token_address: str | None
    fee_amount: str | None  # wei string
    fee_amount_usd: str | None
    _tracing_id: str = ""
    _created_at: str | None = None
    _updated_at: str | None = None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "SwapFee":
        try:
            return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
        except TypeError as exc:
            raise DeserializationError(
                f"Cannot deserialize SwapFee from API response: {exc}",
                details={"received_keys": list(d.keys())},
            ) from exc
