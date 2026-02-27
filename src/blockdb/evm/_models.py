"""Shared models used across all EVM endpoint responses."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .._errors import DeserializationError


class _RequestMixin:
    """Mixin that validates common fields shared by all EVM request dataclasses.

    Applied automatically via ``__post_init__`` when the dataclass is
    instantiated, so invalid inputs are caught at construction time rather
    than at the network boundary.
    """

    def __post_init__(self) -> None:
        chain_id: int = getattr(self, "chain_id", 1)
        if chain_id <= 0:
            raise ValueError(
                f"chain_id must be a positive integer, got {chain_id!r}"
            )
        if hasattr(self, "limit"):
            limit: int = getattr(self, "limit")
            if limit < 1:
                raise ValueError(f"limit must be >= 1, got {limit!r}")


@dataclass
class RequestWindow:
    """Block or timestamp bounds echoed from the request."""

    from_block: int | None = None
    to_block: int | None = None
    from_timestamp: str | None = None
    to_timestamp: str | None = None


@dataclass
class ResponseMeta:
    """Standard ``meta`` envelope present on every list response."""

    chain_id: int
    request_window: RequestWindow
    filters: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "ResponseMeta":
        try:
            window_raw = d.get("request_window") or {}
            return cls(
                chain_id=d["chain_id"],
                request_window=RequestWindow(
                    from_block=window_raw.get("from_block"),
                    to_block=window_raw.get("to_block"),
                    from_timestamp=window_raw.get("from_timestamp"),
                    to_timestamp=window_raw.get("to_timestamp"),
                ),
                filters=d.get("filters") or {},
            )
        except (TypeError, KeyError) as exc:
            raise DeserializationError(
                f"Cannot deserialize ResponseMeta from API response: {exc}",
                details={"received_keys": list(d.keys())},
            ) from exc
