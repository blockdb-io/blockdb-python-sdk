"""Request and response models for POST /evm/raw/* endpoints."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..._errors import DeserializationError
from .._models import _RequestMixin


# ============================================================================
# Shared request helpers
# ============================================================================


@dataclass
class BlocksRequest(_RequestMixin):
    """Request body for ``POST /evm/raw/blocks``.

    Exactly one of the following filter groups must be provided:
    - ``from_block`` + ``to_block``
    - ``from_timestamp`` + ``to_timestamp``
    - ``block_numbers`` or ``block_hashes``
    """

    chain_id: int
    from_block: int | None = None
    to_block: int | None = None
    from_timestamp: str | None = None
    to_timestamp: str | None = None
    block_numbers: list[int] | None = None
    block_hashes: list[str] | None = None
    limit: int = 250
    cursor: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v is not None}


@dataclass
class BlocksSummaryRequest(_RequestMixin):
    """Request body for ``POST /evm/raw/blocks/summary``."""

    chain_id: int
    from_block: int | None = None
    to_block: int | None = None
    from_timestamp: str | None = None
    to_timestamp: str | None = None
    include_fee_histogram: bool = False
    bucket_granularity: str = "total"
    limit: int = 250
    cursor: str | None = None

    def to_dict(self) -> dict[str, Any]:
        # include_fee_histogram (bool) and bucket_granularity (str) are never
        # None, so the comprehension already captures them correctly.
        return {k: v for k, v in self.__dict__.items() if v is not None}


@dataclass
class TransactionsRequest(_RequestMixin):
    """Request body for ``POST /evm/raw/transactions``."""

    chain_id: int
    from_block: int | None = None
    to_block: int | None = None
    from_timestamp: str | None = None
    to_timestamp: str | None = None
    block_numbers: list[int] | None = None
    tx_hashes: list[str] | None = None
    from_addresses: list[str] | None = None
    to_addresses: list[str] | None = None
    created_contract_addresses: list[str] | None = None
    status_success: bool | None = None
    tx_types: list[int] | None = None
    limit: int = 250
    cursor: str | None = None

    def to_dict(self) -> dict[str, Any]:
        d = {k: v for k, v in self.__dict__.items() if v is not None}
        if self.status_success is not None:
            d["status_success"] = self.status_success
        return d


@dataclass
class LogsRequest(_RequestMixin):
    """Request body for ``POST /evm/raw/logs``."""

    chain_id: int
    from_block: int | None = None
    to_block: int | None = None
    from_timestamp: str | None = None
    to_timestamp: str | None = None
    block_numbers: list[int] | None = None
    tx_hashes: list[str] | None = None
    contract_addresses: list[str] | None = None
    topic_zeros: list[str] | None = None
    limit: int = 250
    cursor: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v is not None}


@dataclass
class ContractsRequest(_RequestMixin):
    """Request body for ``POST /evm/raw/contracts``."""

    chain_id: int
    from_block: int | None = None
    to_block: int | None = None
    from_timestamp: str | None = None
    to_timestamp: str | None = None
    contract_addresses: list[str] | None = None
    block_numbers: list[int] | None = None
    limit: int = 250
    cursor: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v is not None}


@dataclass
class FunctionResultsRequest(_RequestMixin):
    """Request body for ``POST /evm/raw/function-results``."""

    chain_id: int
    from_block: int | None = None
    to_block: int | None = None
    from_timestamp: str | None = None
    to_timestamp: str | None = None
    contract_addresses: list[str] | None = None
    signature_hashes: list[str] | None = None
    latest_only: bool = False
    limit: int = 250
    cursor: str | None = None

    def to_dict(self) -> dict[str, Any]:
        # latest_only is bool — never None — so the comprehension captures it.
        return {k: v for k, v in self.__dict__.items() if v is not None}


# ============================================================================
# Response data models
# ============================================================================


@dataclass
class Block:
    """Canonical EVM block header with integrity metadata."""

    block_number: int
    block_hash: str
    parent_block_hash: str
    receipt_root: str
    miner: str
    gas_limit: int
    extra_data: str
    size: int
    timestamp_utc: str
    _tracing_id: str
    _computed_receipt_root: str | None = None
    _computed_receipt_timestamp_utc: str | None = None
    _created_at: str | None = None
    _updated_at: str | None = None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Block":
        try:
            return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
        except TypeError as exc:
            raise DeserializationError(
                f"Cannot deserialize Block from API response: {exc}",
                details={"received_keys": list(d.keys())},
            ) from exc


@dataclass
class FeeHistogramBucket:
    bucket_index: int
    max_effective_gas_price: str
    tx_count: int

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "FeeHistogramBucket":
        try:
            return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
        except TypeError as exc:
            raise DeserializationError(
                f"Cannot deserialize FeeHistogramBucket from API response: {exc}",
                details={"received_keys": list(d.keys())},
            ) from exc


@dataclass
class BlockSummary:
    """Aggregated block statistics bucket."""

    bucket_start: str
    bucket_end: str
    bucket_granularity: str
    block_count: int
    min_block_number: int
    max_block_number: int
    tx_count: int
    successful_tx_count: int
    failed_tx_count: int
    unique_senders: int
    unique_recipients: int
    gas_used: str
    gas_limit: str
    base_fee_per_gas_min: str
    base_fee_per_gas_max: str
    base_fee_per_gas_avg: str
    priority_fee_per_gas_avg: str | None = None
    burned_fees: str | None = None
    net_issuance: str | None = None
    fee_histogram: list[FeeHistogramBucket] = field(default_factory=list)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "BlockSummary":
        try:
            histograms = [FeeHistogramBucket.from_dict(b) for b in d.get("fee_histogram", [])]
            fields = {k: v for k, v in d.items() if k != "fee_histogram" and k in cls.__dataclass_fields__}
            return cls(**fields, fee_histogram=histograms)
        except (TypeError, KeyError) as exc:
            raise DeserializationError(
                f"Cannot deserialize BlockSummary from API response: {exc}",
                details={"received_keys": list(d.keys())},
            ) from exc


@dataclass
class Transaction:
    """Canonical EVM transaction with execution metadata."""

    block_number: int
    block_time: str
    tx_hash: str
    tx_index: int
    from_address: str
    to_address: str | None
    created_contract_address: str | None
    gas_used: int
    effective_gas_price_wei: str
    status_success: bool | None
    root: str | None
    tx_type: int
    _tracing_id: str
    _created_at: str | None = None
    _updated_at: str | None = None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Transaction":
        try:
            return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
        except TypeError as exc:
            raise DeserializationError(
                f"Cannot deserialize Transaction from API response: {exc}",
                details={"received_keys": list(d.keys())},
            ) from exc


@dataclass
class Log:
    """Raw EVM log event with provenance metadata."""

    block_number: int
    block_time: str
    tx_hash: str
    tx_index: int
    log_index: int
    contract_address: str
    topic_zero: str | None
    data_topics: list[str]
    data: str
    _tracing_id: str
    _created_at: str | None = None
    _updated_at: str | None = None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Log":
        try:
            return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
        except TypeError as exc:
            raise DeserializationError(
                f"Cannot deserialize Log from API response: {exc}",
                details={"received_keys": list(d.keys())},
            ) from exc


@dataclass
class Contract:
    """Smart contract deployment record."""

    chain_id: int
    contract_id: str
    contract_address: str
    block_number: int
    block_time: str
    tx_index: int
    trace_address: str
    creator_address: str
    creation_call_type: str
    _tracing_id: str
    _created_at: str | None = None
    _updated_at: str | None = None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Contract":
        try:
            return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
        except TypeError as exc:
            raise DeserializationError(
                f"Cannot deserialize Contract from API response: {exc}",
                details={"received_keys": list(d.keys())},
            ) from exc


@dataclass
class FunctionResult:
    """Cached on-chain function call return value."""

    chain_id: int
    contract_id: str
    contract_address: str
    signature_hash: str
    block_number: int
    timestamp_utc: str
    call_data: str
    result: str
    _tracing_id: str
    _created_at: str | None = None
    _updated_at: str | None = None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "FunctionResult":
        try:
            return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
        except TypeError as exc:
            raise DeserializationError(
                f"Cannot deserialize FunctionResult from API response: {exc}",
                details={"received_keys": list(d.keys())},
            ) from exc
