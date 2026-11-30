"""Concurrent OTP verification and attempt-limit tests."""

from __future__ import annotations

import random
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from app.core.config import get_settings
from app.core.security import hash_otp
from app.database.session import get_session_factory
from app.modules.auth.models import OtpVerification, RefreshToken
from fastapi.testclient import TestClient
from sqlalchemy import func, select


@pytest.fixture()
def auth_client(client: TestClient, require_integration: None) -> TestClient:
    return client


def _phone() -> str:
    return f"+9198{random.randint(10000000, 99999999)}"


def _ip(phone: str) -> str:
    digest = abs(hash(phone)) % 200 + 20
    return f"203.0.113.{digest}"


def test_concurrent_otp_verify_consumes_once(auth_client: TestClient) -> None:
    phone = _phone()
    headers = {"X-Real-IP": _ip(phone)}
    req = auth_client.post(
        "/api/v1/auth/otp/request",
        json={"phone_number": phone, "purpose": "customer_login"},
        headers=headers,
    )
    assert req.status_code == 200
    otp = req.json()["data"]["debug_otp"]
    barrier = threading.Barrier(2)

    def attempt() -> int:
        from app.main import app

        local = TestClient(app)
        barrier.wait(timeout=5)
        resp = local.post(
            "/api/v1/auth/otp/verify",
            json={
                "phone_number": phone,
                "purpose": "customer_login",
                "otp": otp,
            },
            headers=headers,
        )
        return resp.status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = list(pool.map(lambda _: attempt(), range(2)))

    assert statuses.count(200) == 1
    assert statuses.count(401) == 1

    db = get_session_factory()()
    try:
        rows = list(
            db.scalars(
                select(OtpVerification).where(OtpVerification.phone_number == phone)
            )
        )
        consumed = [row for row in rows if row.consumed_at is not None]
        assert len(consumed) >= 1
        from app.modules.users.models import User

        user = db.scalar(select(User).where(User.phone_number == phone))
        assert user is not None
        active_refresh = list(
            db.scalars(
                select(RefreshToken).where(
                    RefreshToken.user_id == user.id,
                    RefreshToken.revoked_at.is_(None),
                )
            )
        )
        assert len(active_refresh) == 1
        success_events = db.scalar(
            select(func.count()).select_from(OtpVerification).where(
                OtpVerification.phone_number == phone,
                OtpVerification.consumed_at.is_not(None),
            )
        )
        assert int(success_events or 0) >= 1
    finally:
        db.close()


def test_concurrent_invalid_attempts_respect_max(
    auth_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OTP_MAX_ATTEMPTS", "3")
    monkeypatch.setenv("OTP_RESEND_COOLDOWN_SECONDS", "0")
    get_settings.cache_clear()

    phone = _phone()
    headers = {"X-Real-IP": _ip(phone)}
    req = auth_client.post(
        "/api/v1/auth/otp/request",
        json={"phone_number": phone, "purpose": "customer_login"},
        headers=headers,
    )
    assert req.status_code == 200
    real_otp = req.json()["data"]["debug_otp"]
    barrier = threading.Barrier(4)

    def bad_attempt() -> int:
        from app.main import app

        local = TestClient(app)
        barrier.wait(timeout=5)
        resp = local.post(
            "/api/v1/auth/otp/verify",
            json={
                "phone_number": phone,
                "purpose": "customer_login",
                "otp": "000000" if real_otp != "000000" else "111111",
            },
            headers=headers,
        )
        return resp.status_code

    with ThreadPoolExecutor(max_workers=4) as pool:
        statuses = list(pool.map(lambda _: bad_attempt(), range(4)))

    assert all(status == 401 for status in statuses)

    db = get_session_factory()()
    try:
        row = db.scalar(
            select(OtpVerification)
            .where(OtpVerification.phone_number == phone)
            .order_by(OtpVerification.id.desc())
        )
        assert row is not None
        assert row.attempts <= row.max_attempts
        # Correct OTP must no longer authenticate after max attempts / consume.
        assert row.consumed_at is not None or row.attempts >= row.max_attempts
    finally:
        db.close()

    late = auth_client.post(
        "/api/v1/auth/otp/verify",
        json={
            "phone_number": phone,
            "purpose": "customer_login",
            "otp": real_otp,
        },
        headers=headers,
    )
    assert late.status_code == 401
    get_settings.cache_clear()


def test_resend_invalidates_previous_otp(auth_client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OTP_RESEND_COOLDOWN_SECONDS", "0")
    get_settings.cache_clear()
    phone = _phone()
    headers = {"X-Real-IP": _ip(phone)}
    first = auth_client.post(
        "/api/v1/auth/otp/request",
        json={"phone_number": phone, "purpose": "customer_login"},
        headers=headers,
    )
    assert first.status_code == 200
    otp1 = first.json()["data"]["debug_otp"]

    second = auth_client.post(
        "/api/v1/auth/otp/request",
        json={"phone_number": phone, "purpose": "customer_login"},
        headers=headers,
    )
    assert second.status_code == 200
    otp2 = second.json()["data"]["debug_otp"]

    stale = auth_client.post(
        "/api/v1/auth/otp/verify",
        json={"phone_number": phone, "purpose": "customer_login", "otp": otp1},
        headers=headers,
    )
    assert stale.status_code == 401

    ok = auth_client.post(
        "/api/v1/auth/otp/verify",
        json={"phone_number": phone, "purpose": "customer_login", "otp": otp2},
        headers=headers,
    )
    assert ok.status_code == 200

    db = get_session_factory()()
    try:
        active = list(
            db.scalars(
                select(OtpVerification).where(
                    OtpVerification.phone_number == phone,
                    OtpVerification.consumed_at.is_(None),
                )
            )
        )
        # No leftover usable OTP rows for this phone/purpose.
        pepper = get_settings().otp_hash_pepper
        usable = [
            row
            for row in active
            if hash_otp(otp1, pepper=pepper) == row.otp_hash
            or hash_otp(otp2, pepper=pepper) == row.otp_hash
        ]
        assert usable == []
    finally:
        db.close()
    get_settings.cache_clear()
