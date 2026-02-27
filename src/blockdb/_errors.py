from __future__ import annotations

from typing import Any


class BlockDbError(Exception):
    """Base class for all errors raised by the BlockDB SDK."""

    def __init__(
        self,
        message: str,
        *,
        code: str | None = None,
        http_status: int | None = None,
        hint: str | None = None,
        retryable: bool = False,
        details: dict[str, Any] | None = None,
        docs_url: str | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.http_status = http_status
        self.hint = hint
        self.retryable = retryable
        self.details = details or {}
        self.docs_url = docs_url

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}("
            f"code={self.code!r}, "
            f"http_status={self.http_status!r}, "
            f"message={self.message!r})"
        )

    @classmethod
    def _from_payload(cls, payload: dict[str, Any], http_status: int) -> "BlockDbError":
        """Construct the most specific subclass from an API error payload."""
        error = payload.get("error", payload)
        code = error.get("code", "UNKNOWN")
        message = error.get("message", str(payload))
        hint = error.get("hint")
        retryable = bool(error.get("retryable", False))
        details = error.get("details")
        docs_url = error.get("docs_url")

        kwargs = dict(
            code=code,
            http_status=http_status,
            hint=hint,
            retryable=retryable,
            details=details,
            docs_url=docs_url,
        )

        mapping: dict[int, type[BlockDbError]] = {
            400: ValidationError,
            401: AuthError,
            403: ForbiddenError,
            404: NotFoundError,
            413: PayloadTooLargeError,
            429: RateLimitError,
        }

        if http_status in mapping:
            return mapping[http_status](message, **kwargs)
        if http_status >= 500:
            return ServerError(message, **kwargs)
        return cls(message, **kwargs)


class AuthError(BlockDbError):
    """Raised when the server returns 401 Unauthorized."""


class ForbiddenError(BlockDbError):
    """Raised when the server returns 403 Forbidden."""


class NotFoundError(BlockDbError):
    """Raised when the server returns 404 Not Found."""


class ValidationError(BlockDbError):
    """Raised when the server returns 400 Bad Request (invalid parameters)."""


class PayloadTooLargeError(BlockDbError):
    """Raised when the server returns 413 (response exceeds 10 MB limit)."""


class RateLimitError(BlockDbError):
    """Raised when the server returns 429 Too Many Requests."""

    @property
    def retry_after_seconds(self) -> float | None:
        """Suggested delay before retrying, from the API error details."""
        v = self.details.get("retry_after_seconds")
        return float(v) if v is not None else None


class ServerError(BlockDbError):
    """Raised for 5xx responses that indicate a server-side problem."""


class TokenRefreshError(AuthError):
    """Raised when token acquisition or refresh fails."""


class DeserializationError(BlockDbError):
    """Raised when an API response payload cannot be mapped to the expected model.

    The ``details`` dict contains ``received_keys`` so callers can inspect which
    fields were actually present in the server's response.
    """
