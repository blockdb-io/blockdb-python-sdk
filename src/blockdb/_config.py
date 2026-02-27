from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Callable

if TYPE_CHECKING:
    from ._telemetry import RequestActivity


@dataclass
class RetryPolicy:
    """Configures automatic retry behaviour for transient failures."""

    max_retries: int = 3
    """Maximum number of retry attempts after the initial request."""

    base_delay: float = 1.0
    """Base delay in seconds for the first backoff interval (exponential schedule)."""

    max_delay: float = 60.0
    """Upper bound on the computed backoff delay (exponential schedule)."""

    jitter: bool = True
    """Add random jitter to prevent thundering-herd problems (exponential schedule)."""

    retryable_status_codes: frozenset[int] = field(
        default_factory=lambda: frozenset({429, 500, 502, 503, 504})
    )
    """HTTP status codes that trigger a retry."""

    retry_delays: list[float] | None = None
    """Explicit per-attempt delay list in seconds.

    When set, overrides the exponential backoff formula entirely.
    The last value is reused if the list is shorter than ``max_retries``.

    Example — 1 s, 5 s, 30 s back-off::

        RetryPolicy(max_retries=3, retry_delays=[1.0, 5.0, 30.0])
    """


@dataclass
class ClientConfig:
    """Top-level configuration for :class:`~blockdb.BlockDbClient`.

    All parameters can be supplied as constructor arguments or overridden
    after construction.  Only ``client_id`` and ``client_secret`` are
    required.
    """

    client_id: str
    """OAuth 2.0 client identifier."""

    client_secret: str
    """OAuth 2.0 client secret.  Treated as sensitive — never logged."""

    # ------------------------------------------------------------------ URLs
    base_url: str = "https://api.blockdb.io/v1"
    """REST API base URL (no trailing slash)."""

    token_url: str = "https://user.blockdb.io/api/authorization/token"
    """OAuth 2.0 token endpoint."""

    # ----------------------------------------------------------------- Scopes
    scopes: str = "offline_access api"
    """Space-separated OAuth 2.0 scopes."""

    # --------------------------------------------------------------- Timeouts
    timeout: float = 30.0
    """Default HTTP request timeout in seconds."""

    connect_timeout: float = 10.0
    """TCP connection timeout in seconds."""

    # ----------------------------------------------------------------- Retry
    retry_policy: RetryPolicy = field(default_factory=RetryPolicy)
    """Controls automatic retry for transient errors."""

    # ----------------------------------------------------------- Rate limiting
    max_requests_per_second: float | None = None
    """Proactive client-side request cap (token bucket).

    When set, the SDK will pace outgoing requests so the sustained rate never
    exceeds this value.  ``None`` (default) means unlimited.

    Example — cap at 5 req/s::

        config = ClientConfig(..., max_requests_per_second=5.0)
    """

    # ---------------------------------------------------------------- Logging
    on_request: Callable[[str, str, dict], None] | None = None
    """Optional hook called before every HTTP request.

    Signature: ``(method, url, body) -> None``
    """

    on_response: Callable[[int, str, dict], None] | None = None
    """Optional hook called after every HTTP response.

    Signature: ``(status_code, url, body) -> None``
    """

    on_activity: "Callable[[RequestActivity], None] | None" = None
    """Structured lifecycle hook fired at :class:`~blockdb._telemetry.ActivityEvent` points.

    Receives a :class:`~blockdb._telemetry.RequestActivity` dataclass with the
    full request context: path, chain_id, attempt, http_status, elapsed_ms, error.

    Wire to any observability backend — OpenTelemetry, Datadog, structured logs.
    See :mod:`blockdb._telemetry` for usage examples.
    """
