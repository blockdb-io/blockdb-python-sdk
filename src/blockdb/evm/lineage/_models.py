"""Models for POST /evm/lineage/* endpoints."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..._errors import DeserializationError
from .._models import _RequestMixin


@dataclass
class LineageRecordRequest(_RequestMixin):
    """Request body for ``POST /evm/lineage/record``."""

    chain_id: int
    tracing_id: str

    def to_dict(self) -> dict[str, Any]:
        return {"chain_id": self.chain_id, "tracing_id": self.tracing_id}


@dataclass
class LineageGenesisRequest(_RequestMixin):
    """Request body for ``POST /evm/lineage/genesis``."""

    chain_id: int
    tracing_id: str

    def to_dict(self) -> dict[str, Any]:
        return {"chain_id": self.chain_id, "tracing_id": self.tracing_id}


@dataclass
class LineageParentsRequest(_RequestMixin):
    """Request body for ``POST /evm/lineage/parents``."""

    chain_id: int
    tracing_id: str
    depth: int | None = None

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {"chain_id": self.chain_id, "tracing_id": self.tracing_id}
        if self.depth is not None:
            d["depth"] = self.depth
        return d


@dataclass
class LineageRecord:
    """A single lineage record response."""

    dataset: str
    record: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "LineageRecord":
        try:
            return cls(dataset=d.get("dataset", ""), record=d.get("record", {}))
        except (TypeError, KeyError) as exc:
            raise DeserializationError(
                f"Cannot deserialize LineageRecord from API response: {exc}",
                details={"received_keys": list(d.keys())},
            ) from exc


@dataclass
class LineageResponse:
    """Wrapper for lineage endpoint single-record responses."""

    meta: dict[str, Any]
    data: LineageRecord

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "LineageResponse":
        try:
            meta = raw.get("meta", {})
            data_raw = raw.get("data", {})
            return cls(meta=meta, data=LineageRecord.from_dict(data_raw))
        except (TypeError, KeyError) as exc:
            raise DeserializationError(
                f"Cannot deserialize LineageResponse from API response: {exc}",
                details={"received_keys": list(raw.keys())},
            ) from exc


@dataclass
class LineageParentsResponse:
    """Wrapper for /evm/lineage/parents which returns a list of records."""

    meta: dict[str, Any]
    data: list[LineageRecord]

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "LineageParentsResponse":
        try:
            meta = raw.get("meta", {})
            data = [LineageRecord.from_dict(r) for r in raw.get("data", [])]
            return cls(meta=meta, data=data)
        except (TypeError, KeyError) as exc:
            raise DeserializationError(
                f"Cannot deserialize LineageParentsResponse from API response: {exc}",
                details={"received_keys": list(raw.keys())},
            ) from exc
