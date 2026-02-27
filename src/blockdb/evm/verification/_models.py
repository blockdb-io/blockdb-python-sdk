"""Models for POST /evm/verify/* endpoints."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..._errors import DeserializationError
from .._models import _RequestMixin


# ============================================================================
# Receipt root verification
# ============================================================================


@dataclass
class ReceiptLog:
    contract_address: str
    topics: list[str]
    data: str


@dataclass
class ReceiptTransaction:
    index: int
    cumulative_gas_used: int
    logs: list[ReceiptLog]
    status: int | None = None
    root: str | None = None


@dataclass
class VerifyReceiptRootRequest(_RequestMixin):
    """Request body for ``POST /evm/verify/receipt-root``."""

    chain_id: int
    block_number: int
    block_hash: str
    receipt_root: str
    transactions: list[ReceiptTransaction]
    limit: int = 250
    cursor: str | None = None

    def to_dict(self) -> dict[str, Any]:
        txs = []
        for tx in self.transactions:
            logs = [
                {"contract_address": lg.contract_address, "topics": lg.topics, "data": lg.data}
                for lg in tx.logs
            ]
            tx_dict: dict[str, Any] = {
                "index": tx.index,
                "cumulative_gas_used": tx.cumulative_gas_used,
                "logs": logs,
            }
            if tx.status is not None:
                tx_dict["status"] = tx.status
            if tx.root is not None:
                tx_dict["root"] = tx.root
            txs.append(tx_dict)
        return {
            "chain_id": self.chain_id,
            "block_number": self.block_number,
            "block_hash": self.block_hash,
            "receipt_root": self.receipt_root,
            "transactions": txs,
            "limit": self.limit,
            **({"cursor": self.cursor} if self.cursor else {}),
        }


# ============================================================================
# Logs bloom verification
# ============================================================================


@dataclass
class VerifyLogsBloomRequest:
    """Request body for ``POST /evm/verify/logs-bloom``."""

    chain_id: int
    block_number: int
    block_hash: str
    logs_bloom: str
    logs: list[dict[str, Any]] = field(default_factory=list)
    limit: int = 250
    cursor: str | None = None

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {
            "chain_id": self.chain_id,
            "block_number": self.block_number,
            "block_hash": self.block_hash,
            "logs_bloom": self.logs_bloom,
            "logs": self.logs,
            "limit": self.limit,
        }
        if self.cursor:
            d["cursor"] = self.cursor
        return d


# ============================================================================
# Response models
# ============================================================================


@dataclass
class VerificationResult:
    """Single verification result record."""

    block_number: int
    block_hash: str
    expected: str
    computed: str
    is_valid: bool
    error: str | None = None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "VerificationResult":
        try:
            return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
        except TypeError as exc:
            raise DeserializationError(
                f"Cannot deserialize VerificationResult from API response: {exc}",
                details={"received_keys": list(d.keys())},
            ) from exc
