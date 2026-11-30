"""Trusted proxy / client IP resolution tests."""

from __future__ import annotations

import random

import pytest
from app.core.config import get_settings
from app.database.session import get_session_factory
from app.modules.auth.models import LoginHistory
from fastapi.testclient import TestClient
from sqlalchemy import select


@pytest.fixture()
def auth_client(client: TestClient, require_integration: None) -> TestClient:
    return client


def _phone() -> str:
    return f"+9198{random.randint(10000000, 99999999)}"


def test_untrusted_peer_ignores_forged_forwarding_headers(
    auth_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("TRUSTED_PROXY_IPS", "")
    monkeypatch.setenv("OTP_RATE_LIMIT_IP_PER_HOUR", "1000")
    get_settings.cache_clear()
    from app.integrations.redis_client import get_redis_client

    get_redis_client().delete("otp:rl:ip:testclient")
    phone = _phone()
    resp = auth_client.post(
        "/api/v1/auth/otp/request",
        json={"phone_number": phone, "purpose": "customer_login"},
        headers={
            "X-Forwarded-For": "203.0.113.9, 198.51.100.1",
            "X-Real-IP": "203.0.113.9",
        },
    )
    assert resp.status_code == 200
    db = get_session_factory()()
    try:
        row = db.scalar(
            select(LoginHistory)
            .where(LoginHistory.phone_number == phone)
            .order_by(LoginHistory.id.desc())
        )
        assert row is not None
        # TestClient peer is "testclient"; forged headers must not win.
        assert row.ip_address == "testclient"
        assert row.ip_address != "203.0.113.9"
    finally:
        db.close()
    get_settings.cache_clear()


def test_trusted_proxy_uses_canonical_real_ip(
    auth_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("TRUSTED_PROXY_IPS", "testclient")
    monkeypatch.setenv("TRUSTED_CLIENT_IP_HEADER", "X-Real-IP")
    get_settings.cache_clear()
    phone = _phone()
    resp = auth_client.post(
        "/api/v1/auth/otp/request",
        json={"phone_number": phone, "purpose": "customer_login"},
        headers={
            "X-Real-IP": "198.51.100.44",
            "X-Forwarded-For": "203.0.113.9, 198.51.100.44",
        },
    )
    assert resp.status_code == 200
    db = get_session_factory()()
    try:
        row = db.scalar(
            select(LoginHistory)
            .where(LoginHistory.phone_number == phone)
            .order_by(LoginHistory.id.desc())
        )
        assert row is not None
        assert row.ip_address == "198.51.100.44"
    finally:
        db.close()
    get_settings.cache_clear()


def test_trusted_proxy_rejects_multi_value_client_header(
    auth_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("TRUSTED_PROXY_IPS", "testclient")
    monkeypatch.setenv("TRUSTED_CLIENT_IP_HEADER", "X-Real-IP")
    monkeypatch.setenv("OTP_RATE_LIMIT_IP_PER_HOUR", "1000")
    get_settings.cache_clear()
    from app.integrations.redis_client import get_redis_client

    get_redis_client().delete("otp:rl:ip:testclient")
    phone = _phone()
    resp = auth_client.post(
        "/api/v1/auth/otp/request",
        json={"phone_number": phone, "purpose": "customer_login"},
        headers={"X-Real-IP": "203.0.113.1, 198.51.100.2"},
    )
    assert resp.status_code == 200
    db = get_session_factory()()
    try:
        row = db.scalar(
            select(LoginHistory)
            .where(LoginHistory.phone_number == phone)
            .order_by(LoginHistory.id.desc())
        )
        assert row is not None
        # Fall back to peer when canonical header is a list.
        assert row.ip_address == "testclient"
    finally:
        db.close()
    get_settings.cache_clear()


def test_rate_limit_uses_resolved_ip(
    auth_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OTP_RATE_LIMIT_PHONE_PER_HOUR", "100")
    monkeypatch.setenv("OTP_RATE_LIMIT_IP_PER_HOUR", "2")
    monkeypatch.setenv("OTP_RESEND_COOLDOWN_SECONDS", "0")
    monkeypatch.setenv("TRUSTED_PROXY_IPS", "testclient")
    get_settings.cache_clear()

    from app.integrations.redis_client import get_redis_client

    ip = "198.51.100.77"
    redis = get_redis_client()
    redis.delete(f"otp:rl:ip:{ip}")

    headers = {"X-Real-IP": ip}
    for _ in range(2):
        phone = _phone()
        assert (
            auth_client.post(
                "/api/v1/auth/otp/request",
                json={"phone_number": phone, "purpose": "customer_login"},
                headers=headers,
            ).status_code
            == 200
        )
    limited = auth_client.post(
        "/api/v1/auth/otp/request",
        json={"phone_number": _phone(), "purpose": "customer_login"},
        headers=headers,
    )
    assert limited.status_code == 429
    get_settings.cache_clear()
