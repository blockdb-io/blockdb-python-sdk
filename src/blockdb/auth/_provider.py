from __future__ import annotations

import asyncio
import base64
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING

import httpx

from .._errors import TokenRefreshError

if TYPE_CHECKING:
    from .._config import ClientConfig

# Tokens expire in 15 min; refresh at 14 min to stay safely ahead of expiry.
_TOKEN_TTL_SECONDS = 15 * 60
_REFRESH_MARGIN_SECONDS = 60  # refresh 1 min before expiry


@dataclass
class _CachedToken:
    access_token: str
    refresh_token: str | None
    expires_at: float  # monotonic clock


class TokenProvider:
    """Manages OAuth 2.0 Client Credentials token lifecycle.

    Tokens are cached in memory and refreshed proactively before expiry.
    All methods are safe for concurrent async use — a single lock ensures
    only one in-flight token fetch at a time.

    This class is intentionally stateless with respect to the HTTP session:
    it accepts an injected :class:`httpx.AsyncClient` so the transport layer
    can share or isolate clients as needed.
    """

    def __init__(self, config: "ClientConfig", http_client: httpx.AsyncClient) -> None:
        self._config = config
        self._http = http_client
        self._cached: _CachedToken | None = None
        self._lock = asyncio.Lock()

    # ---------------------------------------------------------------------- #
    # Public interface
    # ---------------------------------------------------------------------- #

    async def get_token(self) -> str:
        """Return a valid access token, refreshing automatically if needed."""
        async with self._lock:
            if self._needs_refresh():
                await self._refresh()
            assert self._cached is not None
            return self._cached.access_token

    async def invalidate(self) -> None:
        """Force the next :meth:`get_token` call to fetch a fresh token.

        Useful when an endpoint returns 401 to signal a mid-session expiry.
        """
        async with self._lock:
            self._cached = None

    # ---------------------------------------------------------------------- #
    # Internal helpers
    # ---------------------------------------------------------------------- #

    def _needs_refresh(self) -> bool:
        if self._cached is None:
            return True
        return time.monotonic() >= (self._cached.expires_at - _REFRESH_MARGIN_SECONDS)

    async def _refresh(self) -> None:
        """Acquire or refresh the token, updating the in-memory cache."""
        cached = self._cached

        # Prefer refresh_token grant when available; fall back to client_credentials.
        if cached is not None and cached.refresh_token:
            try:
                new = await self._request_refresh_token(cached.refresh_token)
                self._cached = new
                return
            except TokenRefreshError:
                # Refresh token may have expired; fall through to full re-auth.
                pass

        new = await self._request_client_credentials()
        self._cached = new

    async def _request_client_credentials(self) -> _CachedToken:
        body = {
            "grant_type": "client_credentials",
            "scope": self._config.scopes,
        }
        return await self._post_token(body)

    async def _request_refresh_token(self, refresh_token: str) -> _CachedToken:
        body = {
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
        }
        return await self._post_token(body)

    async def _post_token(self, body: dict) -> _CachedToken:
        credentials = base64.b64encode(
            f"{self._config.client_id}:{self._config.client_secret}".encode()
        ).decode()

        try:
            response = await self._http.post(
                self._config.token_url,
                data=body,
                headers={
                    "Authorization": f"Basic {credentials}",
                    "Content-Type": "application/x-www-form-urlencoded",
                },
                timeout=self._config.connect_timeout,
            )
        except httpx.RequestError as exc:
            raise TokenRefreshError(
                f"Network error while fetching token: {exc}"
            ) from exc

        if response.status_code != 200:
            raise TokenRefreshError(
                f"Token endpoint returned HTTP {response.status_code}: {response.text}"
            )

        data = response.json()
        access_token = data.get("access_token")
        if not access_token:
            raise TokenRefreshError(
                f"Token response missing 'access_token': {data.get('error', data)}"
            )

        expires_in = data.get("expires_in", _TOKEN_TTL_SECONDS)
        return _CachedToken(
            access_token=access_token,
            refresh_token=data.get("refresh_token"),
            expires_at=time.monotonic() + float(expires_in),
        )
