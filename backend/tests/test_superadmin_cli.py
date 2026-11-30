"""Super-admin CLI bootstrap / promote and token-version tests."""

from __future__ import annotations

import random

import pytest
from app.core.config import get_settings
from app.database.session import get_session_factory
from app.modules.auth.constants import UserStatus
from app.modules.auth.models import LoginHistory, RefreshToken
from app.modules.users import repository as user_repo
from app.modules.users.models import User
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

ORIGIN = "http://localhost:5173"


@pytest.fixture()
def auth_client(client: TestClient, require_integration: None) -> TestClient:
    return client


def _phone() -> str:
    return f"+9198{random.randint(10000000, 99999999)}"


def _ip(phone: str) -> str:
    digest = abs(hash(phone)) % 200 + 20
    return f"192.0.2.{digest}"


def _headers(phone: str) -> dict[str, str]:
    return {"X-Real-IP": _ip(phone)}


def test_create_leaves_phone_unverified_and_pending(auth_client: TestClient) -> None:
    from app.cli.create_superadmin import main

    phone = _phone()
    assert main(["--phone", phone, "--name", "Pending Admin"]) == 0

    db = get_session_factory()()
    try:
        user = user_repo.get_user_by_phone(db, phone)
        assert user is not None
        assert user.is_phone_verified is False
        assert user.status == UserStatus.PENDING.value
        assert "SUPER_ADMIN" in user_repo.user_role_slugs(user)
        audit = db.scalar(
            select(LoginHistory)
            .where(
                LoginHistory.user_id == user.id,
                LoginHistory.event_type == "superadmin_created",
            )
            .order_by(LoginHistory.id.desc())
        )
        assert audit is not None
        assert audit.success is True
        assert audit.user_agent and "operator=" in audit.user_agent
    finally:
        db.close()


def test_create_does_not_silently_promote_existing(auth_client: TestClient) -> None:
    from app.cli.create_superadmin import main

    phone = _phone()
    headers = _headers(phone)
    req = auth_client.post(
        "/api/v1/auth/otp/request",
        json={"phone_number": phone, "purpose": "customer_login"},
        headers=headers,
    )
    assert req.status_code == 200, req.text
    otp = req.json()["data"]["debug_otp"]
    auth_client.post(
        "/api/v1/auth/otp/verify",
        json={"phone_number": phone, "purpose": "customer_login", "otp": otp},
        headers=headers,
    )
    assert main(["--phone", phone, "--name", "Nope"]) == 1

    db = get_session_factory()()
    try:
        user = user_repo.get_user_by_phone(db, phone)
        assert user is not None
        assert "SUPER_ADMIN" not in user_repo.user_role_slugs(user)
    finally:
        db.close()


def test_promote_requires_verified_active_and_flag(auth_client: TestClient) -> None:
    from app.cli.create_superadmin import main

    phone = _phone()
    assert main(["--phone", phone]) == 0  # PENDING unverified
    assert main(["--phone", phone, "--promote", "--yes"]) == 1  # unverified

    # Activate via OTP admin path after create.
    headers = _headers(phone)
    otp_data = auth_client.post(
        "/api/v1/auth/otp/request",
        json={"phone_number": phone, "purpose": "admin_login"},
        headers=headers,
    ).json()["data"]
    verified = auth_client.post(
        "/api/v1/auth/otp/verify",
        json={
            "phone_number": phone,
            "purpose": "admin_login",
            "otp": otp_data["debug_otp"],
        },
        headers=headers,
    )
    assert verified.status_code == 200
    assert verified.json()["data"]["user"]["is_phone_verified"] is True

    # Suspended cannot be silently reactivated via promote.
    db = get_session_factory()()
    try:
        user = user_repo.get_user_by_phone(db, phone)
        assert user is not None
        user.status = UserStatus.SUSPENDED.value
        db.commit()
    finally:
        db.close()
    assert main(["--phone", phone, "--promote", "--yes"]) == 1

    db = get_session_factory()()
    try:
        user = user_repo.get_user_by_phone(db, phone)
        assert user is not None
        user.status = UserStatus.BLOCKED.value
        db.commit()
    finally:
        db.close()
    assert main(["--phone", phone, "--promote", "--yes"]) == 1


def test_promote_revokes_sessions_and_invalidates_bearer(
    auth_client: TestClient,
) -> None:
    from app.cli.create_superadmin import main

    phone = _phone()
    headers = _headers(phone)
    otp_data = auth_client.post(
        "/api/v1/auth/otp/request",
        json={"phone_number": phone, "purpose": "customer_login"},
        headers=headers,
    ).json()["data"]
    verified = auth_client.post(
        "/api/v1/auth/otp/verify",
        json={
            "phone_number": phone,
            "purpose": "customer_login",
            "otp": otp_data["debug_otp"],
        },
        headers=headers,
    )
    assert verified.status_code == 200
    token = verified.json()["data"]["access_token"]
    me_before = auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_before.status_code == 200

    assert main(["--phone", phone, "--promote", "--yes", "--operator", "test-op"]) == 0

    me_after = auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_after.status_code == 401

    refresh = auth_client.post("/api/v1/auth/refresh", headers={"Origin": ORIGIN})
    assert refresh.status_code == 401

    db = get_session_factory()()
    try:
        user = user_repo.get_user_by_phone(db, phone)
        assert user is not None
        assert user.token_version >= 2
        assert "SUPER_ADMIN" in user_repo.user_role_slugs(user)
        active = list(
            db.scalars(
                select(RefreshToken).where(
                    RefreshToken.user_id == user.id,
                    RefreshToken.revoked_at.is_(None),
                )
            )
        )
        assert active == []
        audit = db.scalar(
            select(LoginHistory)
            .where(
                LoginHistory.user_id == user.id,
                LoginHistory.event_type == "superadmin_promoted",
            )
            .order_by(LoginHistory.id.desc())
        )
        assert audit is not None
        assert "test-op" in (audit.user_agent or "")
    finally:
        db.close()


def test_status_change_invalidates_bearer_and_audits_status(
    auth_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.cli.create_superadmin import main

    admin_phone = _phone()
    assert main(["--phone", admin_phone, "--name", "Admin"]) == 0
    admin_headers = _headers(admin_phone)
    otp_admin = auth_client.post(
        "/api/v1/auth/otp/request",
        json={"phone_number": admin_phone, "purpose": "admin_login"},
        headers=admin_headers,
    ).json()["data"]
    admin_verified = auth_client.post(
        "/api/v1/auth/otp/verify",
        json={
            "phone_number": admin_phone,
            "purpose": "admin_login",
            "otp": otp_admin["debug_otp"],
        },
        headers=admin_headers,
    )
    assert admin_verified.status_code == 200
    admin_token = admin_verified.json()["data"]["access_token"]

    target_phone = _phone()
    target_headers = _headers(target_phone)
    otp_target = auth_client.post(
        "/api/v1/auth/otp/request",
        json={"phone_number": target_phone, "purpose": "customer_login"},
        headers=target_headers,
    ).json()["data"]
    target_verified = auth_client.post(
        "/api/v1/auth/otp/verify",
        json={
            "phone_number": target_phone,
            "purpose": "customer_login",
            "otp": otp_target["debug_otp"],
        },
        headers=target_headers,
    )
    target_token = target_verified.json()["data"]["access_token"]
    target_id = target_verified.json()["data"]["user"]["id"]

    unauthorized = auth_client.patch(
        f"/api/v1/admin/users/{target_id}/status",
        headers={"Authorization": f"Bearer {target_token}"},
        json={"status": "BLOCKED"},
    )
    assert unauthorized.status_code == 403

    suspended = auth_client.patch(
        f"/api/v1/admin/users/{target_id}/status",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"status": "SUSPENDED"},
    )
    assert suspended.status_code == 200

    denied = auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {target_token}"},
    )
    assert denied.status_code == 401

    admin_auth = {"Authorization": f"Bearer {admin_token}"}
    refresh = auth_client.post("/api/v1/auth/refresh", headers={"Origin": ORIGIN})
    assert refresh.status_code == 401
    reactivated = auth_client.patch(
        f"/api/v1/admin/users/{target_id}/status",
        headers=admin_auth,
        json={"status": "ACTIVE"},
    )
    assert reactivated.status_code == 200

    original_add = Session.add

    def reject_status_event(self, instance, **kwargs):
        if isinstance(instance, LoginHistory) and instance.event_type == "admin_user_status_changed":
            raise RuntimeError("test audit persistence failure")
        return original_add(self, instance, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(Session, "add", reject_status_event)
        with pytest.raises(RuntimeError, match="test audit persistence failure"):
            auth_client.patch(
                f"/api/v1/admin/users/{target_id}/status",
                headers=admin_auth,
                json={"status": "BLOCKED"},
            )

    db = get_session_factory()()
    try:
        user = db.get(User, target_id)
        assert user is not None
        assert user.status == "ACTIVE"
        assert user.token_version == 3
        events = db.scalars(
            select(LoginHistory)
            .where(
                LoginHistory.user_id == target_id,
                LoginHistory.event_type == "admin_user_status_changed",
            )
            .order_by(LoginHistory.id)
        ).all()
        assert [(event.previous_status, event.new_status) for event in events] == [
            ("ACTIVE", "SUSPENDED"),
            ("SUSPENDED", "ACTIVE"),
        ]
        from app.core.security import as_utc, utcnow

        for event in events:
            assert event.actor_user_id == admin_verified.json()["data"]["user"]["id"]
            assert event.user_id == target_id
            assert abs((utcnow() - as_utc(event.created_at)).total_seconds()) < 60
    finally:
        db.close()
    assert get_settings()
