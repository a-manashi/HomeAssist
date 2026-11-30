"""Authentication, sessions, and authorization tests."""

from __future__ import annotations

import random

import pytest
from app.core.config import get_settings
from app.core.security import hash_token, verify_otp
from app.database.session import get_session_factory
from app.modules.auth.constants import UserStatus
from app.modules.auth.models import OtpVerification, RefreshToken
from app.modules.users import repository as user_repo
from fastapi.testclient import TestClient
from sqlalchemy import select

ORIGIN = "http://localhost:5173"


@pytest.fixture()
def auth_client(client: TestClient, require_integration: None) -> TestClient:
    return client


def _unique_phone() -> str:
    # Valid Indian mobile pattern; unique per call to avoid OTP cooldown collisions.
    return f"+9198{random.randint(10000000, 99999999)}"


def _ip_for_phone(phone: str) -> str:
    # Isolate Redis IP rate-limit buckets across tests.
    digest = abs(hash(phone)) % 200 + 20
    return f"203.0.113.{digest}"


def _request_otp(
    client: TestClient,
    phone: str,
    purpose: str = "customer_login",
) -> dict:
    response = client.post(
        "/api/v1/auth/otp/request",
        json={"phone_number": phone, "purpose": purpose},
        headers={"X-Real-IP": _ip_for_phone(phone)},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["success"] is True
    assert "debug_otp" in body["data"]
    return body["data"]


def _verify(
    client: TestClient,
    phone: str,
    otp: str,
    purpose: str = "customer_login",
) -> dict:
    response = client.post(
        "/api/v1/auth/otp/verify",
        json={"phone_number": phone, "purpose": purpose, "otp": otp},
        headers={"X-Real-IP": _ip_for_phone(phone)},
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_otp_hash_never_stores_plaintext(require_integration: None) -> None:
    settings = get_settings()
    code = "123456"
    digest = __import__("app.core.security", fromlist=["hash_otp"]).hash_otp(
        code,
        pepper=settings.otp_hash_pepper,
    )
    assert code not in digest
    assert verify_otp(code, digest, pepper=settings.otp_hash_pepper)


def test_customer_otp_lifecycle_and_me(
    auth_client: TestClient,
) -> None:
    phone = _unique_phone()
    otp_data = _request_otp(auth_client, phone)
    verified = _verify(auth_client, phone, otp_data["debug_otp"])
    token = verified["data"]["access_token"]
    assert "CUSTOMER" in verified["data"]["user"]["roles"]

    me = auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me.status_code == 200
    assert me.json()["data"]["phone_number"] == phone

    # OTP row is hashed, not plaintext
    db = get_session_factory()()
    try:
        row = db.scalar(
            select(OtpVerification)
            .where(OtpVerification.phone_number == phone)
            .order_by(OtpVerification.id.desc())
        )
        assert row is not None
        assert otp_data["debug_otp"] not in row.otp_hash
    finally:
        db.close()


def test_refresh_rotation_and_reuse_revokes_family(
    auth_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("REFRESH_CONCURRENT_CONFLICT_SECONDS", "0")
    get_settings.cache_clear()
    phone = _unique_phone()
    otp_data = _request_otp(auth_client, phone)
    verify_resp = auth_client.post(
        "/api/v1/auth/otp/verify",
        json={
            "phone_number": phone,
            "purpose": "customer_login",
            "otp": otp_data["debug_otp"],
        },
        headers={"X-Real-IP": _ip_for_phone(phone)},
    )
    assert verify_resp.status_code == 200
    refresh_cookie = verify_resp.cookies.get(get_settings().refresh_cookie_name)
    assert refresh_cookie

    refresh_resp = auth_client.post(
        "/api/v1/auth/refresh",
        headers={"Origin": ORIGIN},
    )
    assert refresh_resp.status_code == 200
    new_access = refresh_resp.json()["data"]["access_token"]
    assert new_access

    # Outside conflict window, replaying the parent is reuse and revokes the family.
    auth_client.cookies.set(
        get_settings().refresh_cookie_name,
        refresh_cookie,
        path=get_settings().refresh_cookie_path,
    )
    reuse = auth_client.post(
        "/api/v1/auth/refresh",
        headers={"Origin": ORIGIN},
    )
    assert reuse.status_code == 401
    get_settings.cache_clear()


def test_logout_clears_session(auth_client: TestClient) -> None:
    phone = _unique_phone()
    otp_data = _request_otp(auth_client, phone)
    _verify(auth_client, phone, otp_data["debug_otp"])
    logout = auth_client.post(
        "/api/v1/auth/logout",
        headers={"Origin": ORIGIN},
    )
    assert logout.status_code == 200
    refresh = auth_client.post(
        "/api/v1/auth/refresh",
        headers={"Origin": ORIGIN},
    )
    assert refresh.status_code == 401


def test_professional_login_requires_role(auth_client: TestClient) -> None:
    phone = _unique_phone()
    otp_data = _request_otp(auth_client, phone, purpose="professional_login")
    response = auth_client.post(
        "/api/v1/auth/otp/verify",
        json={
            "phone_number": phone,
            "purpose": "professional_login",
            "otp": otp_data["debug_otp"],
        },
    )
    assert response.status_code == 401


def test_admin_login_requires_role(auth_client: TestClient) -> None:
    phone = _unique_phone()
    otp_data = _request_otp(auth_client, phone, purpose="admin_login")
    response = auth_client.post(
        "/api/v1/auth/otp/verify",
        json={
            "phone_number": phone,
            "purpose": "admin_login",
            "otp": otp_data["debug_otp"],
        },
    )
    assert response.status_code in {401, 403}


def test_admin_apis_forbidden_for_customer(auth_client: TestClient) -> None:
    phone = _unique_phone()
    otp_data = _request_otp(auth_client, phone)
    verified = _verify(auth_client, phone, otp_data["debug_otp"])
    token = verified["data"]["access_token"]
    response = auth_client.get(
        "/api/v1/admin/users",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 403


def test_profile_and_address_crud(auth_client: TestClient) -> None:
    phone = _unique_phone()
    otp_data = _request_otp(auth_client, phone)
    verified = _verify(auth_client, phone, otp_data["debug_otp"])
    headers = {"Authorization": f"Bearer {verified['data']['access_token']}"}

    patch = auth_client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"full_name": "Test Customer"},
    )
    assert patch.status_code == 200
    assert patch.json()["data"]["full_name"] == "Test Customer"

    created = auth_client.post(
        "/api/v1/users/me/addresses",
        headers=headers,
        json={
            "label": "Home",
            "recipient_name": "Test Customer",
            "phone_number": phone,
            "address_line_1": "12 Park Street",
            "locality": "Park Street",
            "city": "Kolkata",
            "state": "West Bengal",
            "postal_code": "700016",
            "is_default": True,
        },
    )
    assert created.status_code == 201
    address_id = created.json()["data"]["id"]

    listed = auth_client.get("/api/v1/users/me/addresses", headers=headers)
    assert listed.status_code == 200
    assert len(listed.json()["data"]) >= 1

    updated = auth_client.patch(
        f"/api/v1/users/me/addresses/{address_id}",
        headers=headers,
        json={"label": "Office"},
    )
    assert updated.status_code == 200
    assert updated.json()["data"]["label"] == "Office"

    deleted = auth_client.delete(
        f"/api/v1/users/me/addresses/{address_id}",
        headers=headers,
    )
    assert deleted.status_code == 200


def test_superadmin_cli_bootstrap_and_admin_access(
    auth_client: TestClient,
) -> None:
    phone = _unique_phone()
    from app.cli.create_superadmin import main

    assert main(["--phone", phone, "--name", "Super Admin"]) == 0
    from app.modules.users import repository as users_repo

    db = get_session_factory()()
    try:
        created = users_repo.get_user_by_phone(db, phone)
        assert created is not None
        assert created.is_phone_verified is False
        assert created.status == UserStatus.PENDING.value
    finally:
        db.close()

    otp_data = _request_otp(auth_client, phone, purpose="admin_login")
    verified = _verify(
        auth_client,
        phone,
        otp_data["debug_otp"],
        purpose="admin_login",
    )
    token = verified["data"]["access_token"]
    assert "SUPER_ADMIN" in verified["data"]["user"]["roles"]
    assert verified["data"]["user"]["is_phone_verified"] is True
    assert verified["data"]["user"]["status"] == UserStatus.ACTIVE.value

    users = auth_client.get(
        "/api/v1/admin/users",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert users.status_code == 200
    assert users.json()["success"] is True


def test_csrf_required_for_refresh(auth_client: TestClient) -> None:
    phone = _unique_phone()
    otp_data = _request_otp(auth_client, phone)
    _verify(auth_client, phone, otp_data["debug_otp"])
    response = auth_client.post("/api/v1/auth/refresh")
    assert response.status_code == 403


def test_otp_rate_limit(auth_client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OTP_RATE_LIMIT_PHONE_PER_HOUR", "2")
    monkeypatch.setenv("OTP_RATE_LIMIT_IP_PER_HOUR", "100")
    monkeypatch.setenv("OTP_RESEND_COOLDOWN_SECONDS", "0")
    monkeypatch.setenv("TRUSTED_PROXY_IPS", "testclient")
    get_settings.cache_clear()
    phone = _unique_phone()
    headers = {"X-Real-IP": _ip_for_phone(phone)}
    from app.integrations.redis_client import get_redis_client

    redis = get_redis_client()
    redis.delete(f"otp:rl:phone:{phone}", f"otp:rl:ip:{headers['X-Real-IP']}")

    assert (
        auth_client.post(
            "/api/v1/auth/otp/request",
            json={"phone_number": phone, "purpose": "customer_login"},
            headers=headers,
        ).status_code
        == 200
    )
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
        json={"phone_number": phone, "purpose": "customer_login"},
        headers=headers,
    )
    assert limited.status_code == 429
    get_settings.cache_clear()


def test_refresh_token_stored_as_hash_only(auth_client: TestClient) -> None:
    phone = _unique_phone()
    otp_data = _request_otp(auth_client, phone)
    resp = auth_client.post(
        "/api/v1/auth/otp/verify",
        json={
            "phone_number": phone,
            "purpose": "customer_login",
            "otp": otp_data["debug_otp"],
        },
    )
    raw = resp.cookies.get(get_settings().refresh_cookie_name)
    assert raw
    db = get_session_factory()()
    try:
        rows = list(db.scalars(select(RefreshToken).order_by(RefreshToken.id.desc()).limit(5)))
        assert any(row.token_hash == hash_token(raw) for row in rows)
        assert all(raw not in row.token_hash for row in rows)
    finally:
        db.close()


def test_inactive_user_blocked(auth_client: TestClient) -> None:
    phone = _unique_phone()
    otp_data = _request_otp(auth_client, phone)
    verified = _verify(auth_client, phone, otp_data["debug_otp"])
    user_id = verified["data"]["user"]["id"]

    db = get_session_factory()()
    try:
        user = user_repo.get_user_by_id(db, user_id)
        assert user is not None
        user.status = UserStatus.SUSPENDED.value
        db.commit()
    finally:
        db.close()

    me = auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {verified['data']['access_token']}"},
    )
    assert me.status_code == 403


def test_customer_session_cannot_access_admin_apis(auth_client: TestClient) -> None:
    phone = _unique_phone()
    from app.cli.create_superadmin import main

    assert main(["--phone", phone, "--name", "Admin Dual"]) == 0
    # Activate via admin OTP, then obtain a customer-purpose session.
    otp_admin = _request_otp(auth_client, phone, purpose="admin_login")
    _verify(auth_client, phone, otp_admin["debug_otp"], purpose="admin_login")

    otp_data = _request_otp(auth_client, phone, purpose="customer_login")
    verified = _verify(
        auth_client,
        phone,
        otp_data["debug_otp"],
        purpose="customer_login",
    )
    token = verified["data"]["access_token"]
    denied = auth_client.get(
        "/api/v1/admin/users",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "privileged_session_required"


def test_otp_consumed_before_role_rejection(auth_client: TestClient) -> None:
    phone = _unique_phone()
    otp_data = _request_otp(auth_client, phone, purpose="professional_login")
    first = auth_client.post(
        "/api/v1/auth/otp/verify",
        json={
            "phone_number": phone,
            "purpose": "professional_login",
            "otp": otp_data["debug_otp"],
        },
        headers={"X-Real-IP": _ip_for_phone(phone)},
    )
    assert first.status_code in {401, 403}

    second = auth_client.post(
        "/api/v1/auth/otp/verify",
        json={
            "phone_number": phone,
            "purpose": "professional_login",
            "otp": otp_data["debug_otp"],
        },
        headers={"X-Real-IP": _ip_for_phone(phone)},
    )
    assert second.status_code == 401


def test_csrf_rejects_disallowed_origin_even_with_referer(
    auth_client: TestClient,
) -> None:
    phone = _unique_phone()
    otp_data = _request_otp(auth_client, phone)
    _verify(auth_client, phone, otp_data["debug_otp"])
    response = auth_client.post(
        "/api/v1/auth/refresh",
        headers={
            "Origin": "https://evil.example",
            "Referer": "http://localhost:5173/dashboard",
        },
    )
    assert response.status_code == 403


def test_csrf_accepts_exact_referer_origin(auth_client: TestClient) -> None:
    phone = _unique_phone()
    otp_data = _request_otp(auth_client, phone)
    _verify(auth_client, phone, otp_data["debug_otp"])
    response = auth_client.post(
        "/api/v1/auth/refresh",
        headers={"Referer": "http://localhost:5173/profile"},
    )
    assert response.status_code == 200


def test_csrf_rejects_referer_prefix_spoof(auth_client: TestClient) -> None:
    phone = _unique_phone()
    otp_data = _request_otp(auth_client, phone)
    _verify(auth_client, phone, otp_data["debug_otp"])
    response = auth_client.post(
        "/api/v1/auth/refresh",
        headers={"Referer": "http://localhost:5173.evil.example/"},
    )
    assert response.status_code == 403


def test_cli_promote_revokes_existing_sessions(auth_client: TestClient) -> None:
    phone = _unique_phone()
    otp_data = _request_otp(auth_client, phone)
    verified = _verify(auth_client, phone, otp_data["debug_otp"])
    token = verified["data"]["access_token"]

    from app.cli.create_superadmin import main

    assert main(["--phone", phone, "--name", "Promoted", "--promote", "--yes"]) == 0

    refresh = auth_client.post(
        "/api/v1/auth/refresh",
        headers={"Origin": ORIGIN},
    )
    assert refresh.status_code == 401

    # Bearer must stop working immediately via token_version.
    me = auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me.status_code == 401

