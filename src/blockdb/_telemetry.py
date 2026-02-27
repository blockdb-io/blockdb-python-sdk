"""Structured activity / telemetry model for the BlockDB SDK.

The SDK fires :class:`RequestActivity` events at key lifecycle points.
Wire the ``on_activity`` hook in :class:`~blockdb._config.ClientConfig` to
any observability backend — OpenTelemetry, Datadog, structured logging, etc.

Example — emit OTel spans without adding OTel as an SDK dependency::

    from opentelemetry import trace
    from blockdb import BlockDbClient, ClientConfig, RequestActivity, ActivityEvent

    tracer = trace.get_tracer("my-app")
    spans: dict[int, Any] = {}

    def on_activity(act: RequestActivity) -> None:
        if act.event == ActivityEvent.REQUEST_START:
            span = tracer.start_span(act.operation)
            span.set_attribute("blockdb.path", act.path)
            if act.chain_id is not None:
                span.set_attribute("blockdb.chain_id", act.chain_id)
            spans[id(act)] = span
        elif act.event == ActivityEvent.REQUEST_END:
            span = spans.pop(id(act), None)
            if span:
                if act.http_status:
                    span.set_attribute("http.status_code", act.http_status)
                if act.error:
                    span.record_exception(act.error)
                span.end()

    config = ClientConfig(
        client_id="...",
        client_secret="...",
        on_activity=on_activity,
    )

Example — structured JSON logging::

    import json, logging
    from blockdb import ActivityEvent, RequestActivity

    log = logging.getLogger("blockdb.trace")

    def on_activity(act: RequestActivity) -> None:
        if act.event == ActivityEvent.REQUEST_END:
            log.info(json.dumps({
                "path": act.path,
                "chain_id": act.chain_id,
                "status": act.http_status,
                "elapsed_ms": act.elapsed_ms,
                "attempt": act.attempt,
                "error": str(act.error) if act.error else None,
            }))
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ._errors import BlockDbError


class ActivityEvent(str, Enum):
    """Lifecycle event type emitted by the transport layer."""

    REQUEST_START = "request_start"
    """Fired immediately before the HTTP request is sent (after token acquisition)."""

    REQUEST_END = "request_end"
    """Fired after a final outcome: success, terminal error, or exhausted retries."""

    RETRY = "retry"
    """Fired before each retry sleep, after a retryable error."""


@dataclass
class RequestActivity:
    """Structured record of a single request lifecycle event.

    One :class:`RequestActivity` is fired per :attr:`ActivityEvent`.  For a
    request that succeeds on the first attempt you will receive exactly two
    events: ``REQUEST_START`` followed by ``REQUEST_END``.

    Attributes:
        event:       Which lifecycle point this record describes.
        operation:   Logical operation name, e.g. ``"blockdb.evm.post"``.
        path:        API path relative to ``base_url``, e.g. ``"/evm/raw/blocks"``.
        chain_id:    Value of ``chain_id`` extracted from the request body, or
                     ``None`` if the body did not contain one.
        attempt:     Zero-based attempt counter (0 = first try, 1 = first retry).
        http_status: HTTP response status code, or ``None`` for ``REQUEST_START``
                     and network-level errors.
        elapsed_ms:  Wall-clock duration of this attempt in milliseconds, or
                     ``None`` for ``REQUEST_START`` and ``RETRY`` events.
        error:       The exception that caused a failure or retry, or ``None``
                     for successful ``REQUEST_END`` events.
    """

    event: ActivityEvent
    operation: str
    path: str
    chain_id: int | None
    attempt: int
    http_status: int | None
    elapsed_ms: float | None
    error: "BlockDbError | None"
