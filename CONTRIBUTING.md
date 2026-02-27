# Contributing to the BlockDB Python SDK

Thank you for taking the time to contribute.  This document covers everything
you need to get from a clean checkout to a passing CI run.

---

## Table of contents

1. [Prerequisites](#prerequisites)
2. [Repository layout](#repository-layout)
3. [Development setup](#development-setup)
4. [Running unit tests](#running-unit-tests)
5. [Running integration tests](#running-integration-tests)
6. [Linting and type checking](#linting-and-type-checking)
7. [Project conventions](#project-conventions)
8. [Submitting a pull request](#submitting-a-pull-request)
9. [Release process](#release-process)

---

## Prerequisites

| Tool | Minimum version | Install |
|------|----------------|---------|
| Python | 3.11 | [python.org](https://www.python.org/downloads/) |
| uv | 0.4 | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| git | 2.x | system package manager |

[uv](https://docs.astral.sh/uv/) is used for virtual-environment management,
dependency locking, and running tools.  It is the only non-standard requirement.

---

## Repository layout

```
blockdb-python-sdk/
├── src/blockdb/          # SDK source
│   ├── _config.py        # ClientConfig, RetryPolicy
│   ├── _errors.py        # exception hierarchy
│   ├── _pagination.py    # PagedResponse, async_pages
│   ├── _ratelimit.py     # RateLimiter (token bucket)
│   ├── _telemetry.py     # RequestActivity, ActivityEvent
│   ├── _transport.py     # AsyncTransport
│   ├── _sync.py          # SyncBlockDbClient
│   ├── auth/             # TokenProvider (OAuth 2.0)
│   ├── client.py         # BlockDbClient entry point
│   └── evm/              # per-category clients and models
├── tests/
│   ├── conftest.py       # shared fixtures
│   ├── test_auth.py
│   ├── test_primitives.py
│   ├── test_sync.py
│   ├── test_transport.py
│   └── integration/      # live-API tests (skipped without credentials)
├── pyproject.toml
├── requirements.txt      # pinned production deps
├── requirements-dev.txt  # pinned dev deps
└── CHANGELOG.md
```

---

## Development setup

```bash
# 1. Clone the repo
git clone https://github.com/blockdb-io/blockdb-python-sdk.git
cd blockdb-python-sdk

# 2. Create an isolated virtual environment (Python 3.11+)
uv venv --python 3.11

# 3. Activate it
source .venv/bin/activate        # macOS / Linux
# .venv\Scripts\activate         # Windows

# 4. Install the SDK in editable mode with all dev and lint extras
uv pip install -e ".[dev,lint]"
```

Everything is now installed and the `blockdb` package resolves to `src/blockdb`
so changes take effect immediately without reinstalling.

---

## Running unit tests

```bash
# Run all unit tests (integration tests are excluded by default)
pytest

# Run a specific test file
pytest tests/test_transport.py

# Run with verbose output
pytest -v

# Run with coverage (requires pytest-cov — install separately)
pytest --cov=blockdb --cov-report=term-missing
```

Unit tests use [respx](https://lundberg.github.io/respx/) to mock all HTTP
calls; **no network access is required**.

---

## Running integration tests

Integration tests call the live BlockDB API and require real credentials.

```bash
export BLOCKDB_CLIENT_ID=your-client-id
export BLOCKDB_CLIENT_SECRET=your-client-secret

# Optional overrides
export BLOCKDB_TEST_CHAIN_ID=1          # default: 1 (Ethereum mainnet)
export BLOCKDB_TEST_FROM_BLOCK=21000000 # default: 21000000
export BLOCKDB_TEST_TO_BLOCK=21000010   # default: 21000010

pytest -m integration -v
```

If the environment variables are absent the tests are skipped automatically
(`pytest.skip`), so the standard `pytest` run is always safe to execute
without credentials.

---

## Linting and type checking

```bash
# Check formatting and lint rules (ruff)
ruff check src/ tests/

# Auto-fix safe issues
ruff check --fix src/ tests/

# Enforce formatting
ruff format src/ tests/

# Static type checking (mypy — strict mode)
mypy

# Or run both together
ruff check src/ tests/ && mypy
```

All CI checks must pass before a PR is merged.  You can replicate the full CI
run locally with:

```bash
ruff check src/ tests/ && mypy && pytest
```

---

## Project conventions

### Code style

- Line length: 100 characters (enforced by ruff).
- All public functions, classes, and dataclass fields must have docstrings.
- No commented-out code in committed files.
- Avoid bare `except:` — always name the exception type.

### Model design

- API response models are `@dataclass` classes with a `from_dict(cls, d)` class
  method.  All `from_dict` methods must wrap the constructor in
  `try/except (TypeError, KeyError)` and re-raise as `DeserializationError`.
- Request models provide a `to_dict()` method.  Boolean and non-None defaults
  must be preserved (do not filter with `if v is not None` alone — see existing
  patterns in `evm/primitives/_models.py`).

### Error handling

- SDK-level errors inherit from `BlockDbError`.
- Never raise `ValueError` or raw `TypeError` to callers — always use a
  `BlockDbError` subclass.

### Testing

- Every new public method needs at least one unit test.
- Tests that touch the network must live in `tests/integration/` and be marked
  `@pytest.mark.integration`.
- Use `respx` to mock HTTP in unit tests — never make real network calls in
  `tests/` (outside `integration/`).

### Changelog

Every PR that changes user-visible behaviour **must** add an entry under
`## [Unreleased]` in `CHANGELOG.md` using the
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) format:

```markdown
### Added / Changed / Fixed / Removed
- Short description of the change.
```

---

## Submitting a pull request

1. Fork the repository and create a feature branch from `main`:
   ```bash
   git checkout -b feat/my-feature
   ```
2. Make your changes, keeping commits focused and the history clean.
3. Ensure all checks pass locally:
   ```bash
   ruff check src/ tests/ && mypy && pytest
   ```
4. Push your branch and open a PR against `main`.
5. Fill in the PR template — include a summary, motivation, and testing notes.
6. A maintainer will review and request changes if needed.  Once approved, the
   PR is squash-merged.

**Commit message format** (conventional commits):
```
feat: add pool_ids filter to ReservesRequest
fix: correct to_dict serialization of boolean fields
docs: expand RateLimiter docstring with Jupyter note
test: add integration test for cursor pagination
```

---

## Release process

Releases are handled by maintainers.  The process is:

1. Update `version` in `pyproject.toml` and `__version__` in
   `src/blockdb/__init__.py`.
2. Move `## [Unreleased]` entries in `CHANGELOG.md` to the new version section
   with today's date.
3. Regenerate pinned requirements:
   ```bash
   uv pip compile pyproject.toml --no-header -o requirements.txt
   uv pip compile pyproject.toml --extra dev --no-header -o requirements-dev.txt
   ```
4. Open a release PR, get it approved, and merge to `main`.
5. Tag the merge commit: `git tag v0.x.y && git push origin v0.x.y`.
6. CI publishes the package to PyPI automatically via the `publish` workflow.
