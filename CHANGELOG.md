# Changelog

All notable changes to the BlockDB Python SDK will be documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
This project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

### Added
- **Proactive rate limiting** — `ClientConfig.max_requests_per_second` wires a
  token-bucket `RateLimiter` into the transport, pacing requests before they
  ever reach the server (eliminates avoidable 429 responses).
- **Explicit retry delays** — `RetryPolicy.retry_delays: list[float]` accepts a
  fixed delay schedule (e.g. `[1.0, 5.0, 30.0]`) that overrides the default
  exponential backoff.  The last value is reused when the list is exhausted.
- **Structured activity hooks** — `ClientConfig.on_activity` fires a
  `RequestActivity` dataclass at `REQUEST_START`, `REQUEST_END`, and `RETRY`
  events.  Wire to OTel, Datadog, structured logging, or any custom backend
  without adding an SDK dependency.  `ActivityEvent` and `RequestActivity` are
  exported from the top-level package.
- **`DeserializationError`** — a new `BlockDbError` subclass raised whenever an
  API response cannot be mapped to the expected model class.  Includes a
  `details["received_keys"]` list for diagnostics.  All `from_dict()` methods
  across every model now wrap `TypeError` / `KeyError` into this error.
- **`CONTRIBUTING.md`** — contributor guide covering environment setup, running
  tests, linting, and the PR workflow.
- **Integration tests** — `tests/integration/` with a `@pytest.mark.integration`
  marker; skipped automatically when credentials are absent.
- **`requirements.txt` / `requirements-dev.txt`** — pinned dependency files for
  pip users.

### Fixed
- `SyncBlockDbClient` now runs all calls through a single persistent background
  event loop, enabling correct httpx connection pooling across sequential calls.
- `FeeHistogramBucket.from_dict` now filters unknown API fields via
  `__dataclass_fields__` (previously `cls(**d)` would explode on new fields).
- `RetryPolicy.retryable_status_codes` is now actually consulted during retries
  (previously the field existed but was never read by the transport).
- Removed dead `_SyncEvmPrimitivesProxy` class and `if TYPE_CHECKING: pass` block.

## [0.1.0] — 2025-02-27

### Added
- Initial release of the official BlockDB Python SDK.
- `BlockDbClient` async entry point with context-manager support.
- `SyncBlockDbClient` synchronous facade and `run_sync()` helper.
- OAuth 2.0 Client Credentials + Refresh Token flow via `TokenProvider`.
  - In-memory token caching with proactive refresh 60 s before expiry.
  - Automatic fallback to `client_credentials` when refresh token expires.
- `AsyncTransport` with configurable exponential back-off retries (429/5xx).
- `PagedResponse[T]` and `async_pages()` cursor-pagination helper.
- Structured exception hierarchy: `BlockDbError`, `AuthError`, `RateLimitError`,
  `ValidationError`, `ForbiddenError`, `NotFoundError`, `PayloadTooLargeError`,
  `ServerError`, `TokenRefreshError`.
- Full endpoint coverage across all BlockDB EVM categories:
  - **Primitives**: blocks, blocks summary, transactions, logs, contracts, function results.
  - **Entities**: ERC-20/721/1155 tokens, pools, fee terms.
  - **Reserves**: pool reserve snapshots.
  - **Swaps**: per-swap fee accounting.
  - **Yields**: rolling yield predictions and ranges.
  - **Prices**: crypto OHLC/VWAP/LWAP/depth/prints/impact-grid; fiat OHLC/VWAP.
  - **Lineage**: record, genesis, parents.
  - **Verification**: receipt root, logs bloom.
  - **Transfers**: token transfers.
  - **TVL**: USD TVL snapshots.
- `ClientConfig` and `RetryPolicy` dataclasses for full configuration control.
- Logging hooks (`on_request`, `on_response`) for observability.
- Custom `httpx.AsyncClient` injection for advanced use cases.
- 26 unit tests covering auth lifecycle, transport retry logic, and endpoint clients.
- PEP 561 `py.typed` marker — full static type support.

[Unreleased]: https://github.com/blockdb-io/blockdb-python-sdk/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/blockdb-io/blockdb-python-sdk/releases/tag/v0.1.0
