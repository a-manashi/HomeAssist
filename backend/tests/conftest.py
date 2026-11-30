"""Shared pytest fixtures.

Configuration source of truth is the same as the application:
`app.core.config.Settings` / `get_settings()` loading process environment and
`.env` files. This module does not invent alternate database credentials.

Host-side integration tests against Docker Compose should export Mode B
connection settings before pytest starts (see `scripts/test.sh`).
"""

from __future__ import annotations

import os
from collections.abc import Generator

import pytest
from app.core.config import get_settings
from app.database.session import reset_engine
from app.integrations.redis_client import close_redis_client
from fastapi.testclient import TestClient

# Optional mode: skip MySQL/Redis/Celery integration tests only when explicitly set.
SKIP_INTEGRATION = os.getenv("HOMEASSIST_SKIP_INTEGRATION", "").lower() in {
    "1",
    "true",
    "yes",
}

get_settings.cache_clear()
reset_engine()
close_redis_client()


@pytest.fixture()
def settings():
    get_settings.cache_clear()
    reset_engine()
    close_redis_client()
    return get_settings()


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    from app.main import app

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def require_integration() -> None:
    if SKIP_INTEGRATION:
        pytest.skip(
            "Integration tests skipped because HOMEASSIST_SKIP_INTEGRATION is set"
        )


@pytest.fixture(autouse=True)
def _trust_testclient_as_proxy(
    monkeypatch: pytest.MonkeyPatch,
    request: pytest.FixtureRequest,
) -> Generator[None, None, None]:
    """Isolate Redis IP rate-limit buckets via unique X-Real-IP in tests.

    TestClient's TCP peer is always ``testclient``. When that peer is trusted,
    handlers honor per-request ``X-Real-IP`` so suites do not share one IP bucket.
    Tests that assert untrusted-peer behaviour should override TRUSTED_PROXY_IPS.
    """
    if "require_integration" not in request.fixturenames:
        yield
        return
    monkeypatch.setenv("TRUSTED_PROXY_IPS", "testclient")
    monkeypatch.setenv("TRUSTED_CLIENT_IP_HEADER", "X-Real-IP")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
