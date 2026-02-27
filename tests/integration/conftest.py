"""Fixtures for integration tests against the live BlockDB API.

Integration tests are skipped automatically when the required environment
variables are absent.  To run them::

    export BLOCKDB_CLIENT_ID=your-client-id
    export BLOCKDB_CLIENT_SECRET=your-client-secret
    pytest -m integration

Optional:
    export BLOCKDB_TEST_CHAIN_ID=1          # default: 1 (Ethereum mainnet)
    export BLOCKDB_TEST_FROM_BLOCK=21000000 # default: 21000000
    export BLOCKDB_TEST_TO_BLOCK=21000010   # default: 21000010
"""

from __future__ import annotations

import os

import pytest

from blockdb import BlockDbClient
from blockdb._config import ClientConfig, RetryPolicy


def _require_env(*names: str) -> dict[str, str]:
    missing = [n for n in names if not os.environ.get(n)]
    if missing:
        pytest.skip(f"Integration test requires env vars: {', '.join(missing)}")
    return {n: os.environ[n] for n in names}


@pytest.fixture(scope="session")
def int_config() -> ClientConfig:
    """Build a ClientConfig from environment variables, skipping if absent."""
    env = _require_env("BLOCKDB_CLIENT_ID", "BLOCKDB_CLIENT_SECRET")
    return ClientConfig(
        client_id=env["BLOCKDB_CLIENT_ID"],
        client_secret=env["BLOCKDB_CLIENT_SECRET"],
        retry_policy=RetryPolicy(max_retries=2, base_delay=1.0, jitter=False),
    )


@pytest.fixture(scope="session")
def chain_id() -> int:
    return int(os.environ.get("BLOCKDB_TEST_CHAIN_ID", "1"))


@pytest.fixture(scope="session")
def from_block() -> int:
    return int(os.environ.get("BLOCKDB_TEST_FROM_BLOCK", "21000000"))


@pytest.fixture(scope="session")
def to_block() -> int:
    return int(os.environ.get("BLOCKDB_TEST_TO_BLOCK", "21000010"))
