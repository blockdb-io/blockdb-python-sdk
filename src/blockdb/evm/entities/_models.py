"""Models for POST /evm/tokens/* and /evm/pools* endpoints."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..._errors import DeserializationError
from .._models import _RequestMixin


# ============================================================================
# Request models
# ============================================================================


@dataclass
class TokensErc20Request(_RequestMixin):
    """Request body for ``POST /evm/tokens/erc20``."""

    chain_id: int
    from_block: int | None = None
    to_block: int | None = None
    from_timestamp: str | None = None
    to_timestamp: str | None = None
    contract_address: str | None = None
    limit: int = 250
    cursor: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v is not None}


@dataclass
class TokensErc721Request(_RequestMixin):
    """Request body for ``POST /evm/tokens/erc721``."""

    chain_id: int
    from_block: int | None = None
    to_block: int | None = None
    from_timestamp: str | None = None
    to_timestamp: str | None = None
    contract_address: str | None = None
    limit: int = 250
    cursor: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v is not None}


@dataclass
class TokensErc1155Request(_RequestMixin):
    """Request body for ``POST /evm/tokens/erc1155``."""

    chain_id: int
    from_block: int | None = None
    to_block: int | None = None
    from_timestamp: str | None = None
    to_timestamp: str | None = None
    contract_address: str | None = None
    limit: int = 250
    cursor: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v is not None}


@dataclass
class PoolsRequest(_RequestMixin):
    """Request body for ``POST /evm/pools``."""

    chain_id: int
    from_block: int | None = None
    to_block: int | None = None
    from_timestamp: str | None = None
    to_timestamp: str | None = None
    address: str | None = None
    exchange_ids: list[int] | None = None
    pool_type_ids: list[int] | None = None
    limit: int = 250
    cursor: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v is not None}


@dataclass
class FeeTermsRequest(_RequestMixin):
    """Request body for ``POST /evm/pools/fee-terms``."""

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


# ============================================================================
# Response data models
# ============================================================================


@dataclass
class TokenErc20:
    """ERC-20 token registry record."""

    chain_id: int
    contract_address: str
    block_number: int
    block_time: str
    tx_index: int
    name: str | None
    symbol: str | None
    decimals: int | None
    _tracing_id: str
    _parent_tracing_ids: list[str] = field(default_factory=list)
    _created_at: str | None = None
    _updated_at: str | None = None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "TokenErc20":
        try:
            return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
        except TypeError as exc:
            raise DeserializationError(
                f"Cannot deserialize TokenErc20 from API response: {exc}",
                details={"received_keys": list(d.keys())},
            ) from exc


@dataclass
class TokenErc721:
    """ERC-721 (NFT) token registry record."""

    chain_id: int
    contract_address: str
    block_number: int
    block_time: str
    tx_index: int
    name: str | None = None
    symbol: str | None = None
    _tracing_id: str = ""
    _parent_tracing_ids: list[str] = field(default_factory=list)
    _created_at: str | None = None
    _updated_at: str | None = None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "TokenErc721":
        try:
            return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
        except TypeError as exc:
            raise DeserializationError(
                f"Cannot deserialize TokenErc721 from API response: {exc}",
                details={"received_keys": list(d.keys())},
            ) from exc


@dataclass
class TokenErc1155:
    """ERC-1155 (multi-token) registry record."""

    chain_id: int
    contract_address: str
    block_number: int
    block_time: str
    tx_index: int
    _tracing_id: str = ""
    _parent_tracing_ids: list[str] = field(default_factory=list)
    _created_at: str | None = None
    _updated_at: str | None = None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "TokenErc1155":
        try:
            return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
        except TypeError as exc:
            raise DeserializationError(
                f"Cannot deserialize TokenErc1155 from API response: {exc}",
                details={"received_keys": list(d.keys())},
            ) from exc


@dataclass
class Pool:
    """AMM pool registry record."""

    chain_id: int
    uid: str
    address: str | None
    pool_id: str | None
    exchange_id: int
    pool_type_id: int
    block_number: int
    block_time: str
    tx_index: int
    token_addresses: list[str] = field(default_factory=list)
    _tracing_id: str = ""
    _parent_tracing_ids: list[str] = field(default_factory=list)
    _created_at: str | None = None
    _updated_at: str | None = None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Pool":
        try:
            return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
        except TypeError as exc:
            raise DeserializationError(
                f"Cannot deserialize Pool from API response: {exc}",
                details={"received_keys": list(d.keys())},
            ) from exc


@dataclass
class FeeTerm:
    """Pool fee configuration record."""

    chain_id: int
    pool_uid: str
    block_number: int
    block_time: str
    fee_numerator: str | None = None
    fee_denominator: str | None = None
    fee_absolute: str | None = None
    _tracing_id: str = ""
    _created_at: str | None = None
    _updated_at: str | None = None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "FeeTerm":
        try:
            return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
        except TypeError as exc:
            raise DeserializationError(
                f"Cannot deserialize FeeTerm from API response: {exc}",
                details={"received_keys": list(d.keys())},
            ) from exc
