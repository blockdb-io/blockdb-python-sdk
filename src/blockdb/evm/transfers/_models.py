"""Models for POST /evm/transfers/token-transfers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..._errors import DeserializationError
from .._models import _RequestMixin


@dataclass
class TokenTransfersRequest(_RequestMixin):
    chain_id: int
    from_block: int | None = None
    to_block: int | None = None
    from_timestamp: str | None = None
    to_timestamp: str | None = None
    block_numbers: list[int] | None = None
    tx_hashes: list[str] | None = None
    token_addresses: list[str] | None = None
    from_addresses: list[str] | None = None
    to_addresses: list[str] | None = None
    limit: int = 250
    cursor: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v is not None}


@dataclass
class TokenTransfer:
    """ERC-20/721/1155 token transfer event."""

    chain_id: int
    block_number: int
    block_time: str
    tx_hash: str
    tx_index: int
    log_index: int
    token_address: str
    from_address: str
    to_address: str
    token_id: str | None  # for ERC-721/1155
    amount: str | None   # for ERC-20/1155 (wei string)
    _tracing_id: str = ""
    _created_at: str | None = None
    _updated_at: str | None = None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "TokenTransfer":
        try:
            return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
        except TypeError as exc:
            raise DeserializationError(
                f"Cannot deserialize TokenTransfer from API response: {exc}",
                details={"received_keys": list(d.keys())},
            ) from exc
