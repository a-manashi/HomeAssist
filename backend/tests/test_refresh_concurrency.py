"""Refresh concurrency, reuse, and logout family revocation tests."""

from __future__ import annotations

import random
from concurrent.futures import ThreadPoolExecutor

import pytest
from app.core.config import get_settings
from app.core.security import hash_token
from app.database.session import get_session_factory
from app.modules.auth.models import RefreshToken
from fastapi.testclient import TestClient
from sqlalchemy import select

ORIGIN = "http://localhost:5173"


@pytest.fixture()
def auth_client(client: TestClient, require_integration: None) -> TestClient:
    return client


def _phone() -> str:
    return f"+9198{random.randint(10000000, 99999999)}"


def _ip(phone: str) -> str:
    digest = abs(hash(phone)) % 200 + 20
    return f"198.51.100.{digest}"


def _login(client: TestClient) -> tuple[str, str]:
    phone = _phone()
    headers = {"X-Real-IP": _ip(phone)}
    req = client.post(
        "/api/v1/auth/otp/request",
        json={"phone_number": phone, "purpose": "customer_login"},
        headers=headers,
    )
    assert req.status_code == 200, req.text
    otp = req.json()["data"]["debug_otp"]
    verify = client.post(
        "/api/v1/auth/otp/verify",
        json={"phone_number": phone, "purpose": "customer_login", "otp": otp},
        headers=headers,
    )
    assert verify.status_code == 200, verify.text
    cookie_name = get_settings().refresh_cookie_name
    raw = verify.cookies.get(cookie_name)
    assert raw
    return phone, raw


def test_successful_single_refresh(auth_client: TestClient) -> None:
    _, parent = _login(auth_client)
    first = auth_client.post("/api/v1/auth/refresh", headers={"Origin": ORIGIN})
    assert first.status_code == 200
    assert first.json()["data"]["access_token"]
    successor = first.cookies.get(get_settings().refresh_cookie_name)
    assert successor and successor != parent


def test_concurrent_refresh_single_successor_conflict(
    auth_client: TestClient,
) -> None:
    _, parent = _login(auth_client)
    cookie_name = get_settings().refresh_cookie_name
    path = get_settings().refresh_cookie_path

    def do_refresh() -> tuple[int, str | None, dict | None]:
        from app.main import app

        local = TestClient(app)
        local.cookies.set(cookie_name, parent, path=path)
        resp = local.post("/api/v1/auth/refresh", headers={"Origin": ORIGIN})
        body = resp.json() if resp.content else None
        successor = resp.cookies.get(cookie_name)
        return resp.status_code, successor, body

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: do_refresh(), range(4)))

    statuses = [status for status, _, _ in results]
    assert statuses.count(200) == 1
    assert all(status in {200, 409} for status in statuses)
    assert statuses.count(409) >= 1

    winners = [body for status, _, body in results if status == 200]
    assert len(winners) == 1
    assert winners[0]["data"]["access_token"]

    for status, _token, body in results:
        if status == 409:
            assert body is not None
            assert body["error"]["code"] == "refresh_already_processed"
            # Conflict must not mint an access token.
            assert "access_token" not in (body.get("data") or {})

    successors = {token for status, token, _ in results if status == 200 and token}
    assert len(successors) == 1
    winner_cookie = next(iter(successors))

    # Retry with the updated cookie succeeds; parent still does not.
    from app.main import app

    retry = TestClient(app)
    retry.cookies.set(cookie_name, winner_cookie, path=path)
    assert retry.post("/api/v1/auth/refresh", headers={"Origin": ORIGIN}).status_code == 200

    conflict_again = TestClient(app)
    conflict_again.cookies.set(cookie_name, parent, path=path)
    parent_retry = conflict_again.post("/api/v1/auth/refresh", headers={"Origin": ORIGIN})
    assert parent_retry.status_code in {409, 401}

    db = get_session_factory()()
    try:
        parent_row = db.scalar(
            select(RefreshToken).where(RefreshToken.token_hash == hash_token(parent))
        )
        assert parent_row is not None
        assert parent_row.revoked_at is not None
        assert parent_row.replaced_by_token_id is not None
        active = list(
            db.scalars(
                select(RefreshToken).where(
                    RefreshToken.token_family_id == parent_row.token_family_id,
                    RefreshToken.revoked_at.is_(None),
                )
            )
        )
        # After successful retry there is still exactly one active successor.
        assert len(active) == 1
    finally:
        db.close()


def test_reuse_outside_conflict_window_revokes_family(
    auth_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("REFRESH_CONCURRENT_CONFLICT_SECONDS", "0")
    get_settings.cache_clear()
    _, parent = _login(auth_client)
    cookie_name = get_settings().refresh_cookie_name
    path = get_settings().refresh_cookie_path

    first = auth_client.post("/api/v1/auth/refresh", headers={"Origin": ORIGIN})
    assert first.status_code == 200
    successor = first.cookies.get(cookie_name)
    assert successor
    assert successor != parent
    assert first.json()["data"]["access_token"]

    auth_client.cookies.set(cookie_name, parent, path=path)
    reuse = auth_client.post("/api/v1/auth/refresh", headers={"Origin": ORIGIN})
    assert reuse.status_code == 401
    assert "access_token" not in (reuse.json().get("data") or {})

    auth_client.cookies.set(cookie_name, successor, path=path)
    again = auth_client.post("/api/v1/auth/refresh", headers={"Origin": ORIGIN})
    assert again.status_code == 401
    get_settings.cache_clear()


def test_conflict_does_not_revoke_successor(
    auth_client: TestClient,
) -> None:
    _, parent = _login(auth_client)
    cookie_name = get_settings().refresh_cookie_name
    path = get_settings().refresh_cookie_path

    first = auth_client.post("/api/v1/auth/refresh", headers={"Origin": ORIGIN})
    assert first.status_code == 200
    successor = first.cookies.get(cookie_name)
    assert successor

    auth_client.cookies.set(cookie_name, parent, path=path)
    conflict = auth_client.post("/api/v1/auth/refresh", headers={"Origin": ORIGIN})
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "refresh_already_processed"

    auth_client.cookies.set(cookie_name, successor, path=path)
    ok = auth_client.post("/api/v1/auth/refresh", headers={"Origin": ORIGIN})
    assert ok.status_code == 200


def test_logout_revokes_successor_when_parent_already_revoked(
    auth_client: TestClient,
) -> None:
    _, parent = _login(auth_client)
    cookie_name = get_settings().refresh_cookie_name
    path = get_settings().refresh_cookie_path

    rotated = auth_client.post("/api/v1/auth/refresh", headers={"Origin": ORIGIN})
    assert rotated.status_code == 200
    successor = rotated.cookies.get(cookie_name)
    assert successor

    auth_client.cookies.set(cookie_name, parent, path=path)
    logout = auth_client.post("/api/v1/auth/logout", headers={"Origin": ORIGIN})
    assert logout.status_code == 200

    auth_client.cookies.set(cookie_name, successor, path=path)
    refresh = auth_client.post("/api/v1/auth/refresh", headers={"Origin": ORIGIN})
    assert refresh.status_code == 401


def test_logout_is_idempotent(auth_client: TestClient) -> None:
    _, parent = _login(auth_client)
    first = auth_client.post("/api/v1/auth/logout", headers={"Origin": ORIGIN})
    second = auth_client.post("/api/v1/auth/logout", headers={"Origin": ORIGIN})
    assert first.status_code == 200
    assert second.status_code == 200
    assert parent


def test_logout_all_revokes_all_sessions(auth_client: TestClient) -> None:
    _, _parent = _login(auth_client)
    refresh = auth_client.post("/api/v1/auth/refresh", headers={"Origin": ORIGIN})
    assert refresh.status_code == 200
    access = refresh.json()["data"]["access_token"]
    resp = auth_client.post(
        "/api/v1/auth/logout-all",
        headers={"Origin": ORIGIN, "Authorization": f"Bearer {access}"},
    )
    assert resp.status_code == 200
    again = auth_client.post("/api/v1/auth/refresh", headers={"Origin": ORIGIN})
    assert again.status_code == 401


def test_logout_does_not_affect_other_user(auth_client: TestClient) -> None:
    _, parent_a = _login(auth_client)
    cookie_name = get_settings().refresh_cookie_name
    path = get_settings().refresh_cookie_path

    from app.main import app

    client_b = TestClient(app)
    _, parent_b = _login(client_b)

    auth_client.cookies.set(cookie_name, parent_a, path=path)
    assert auth_client.post("/api/v1/auth/logout", headers={"Origin": ORIGIN}).status_code == 200

    client_b.cookies.set(cookie_name, parent_b, path=path)
    still_ok = client_b.post("/api/v1/auth/refresh", headers={"Origin": ORIGIN})
    assert still_ok.status_code == 200
