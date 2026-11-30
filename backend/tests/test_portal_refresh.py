"""Portal cookie selection and database purpose enforcement."""

import random

import pytest
from app.core.config import get_settings
from app.core.security import decode_access_token
from app.database.session import get_db, get_session_factory
from app.modules.auth import repository
from app.modules.auth import router as auth_router
from app.modules.auth.constants import OtpPurpose, RoleSlug
from app.modules.auth.cookies import COOKIE_NAMES
from app.modules.auth.models import RefreshToken
from app.modules.users import repository as users
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

PORTALS = list(OtpPurpose)
CUSTOMER_ORIGIN = b"http://localhost:5173"
ADMIN_ORIGIN = b"http://localhost:5175"


def _post_raw_refresh(client: TestClient, headers: list[tuple[bytes, bytes]]):
    async def with_raw_headers(scope, receive, send):
        # HTTPX normalizes names before invoking ASGI. Inject at the ASGI
        # boundary to preserve both repeated fields and their original case.
        scope = {**scope, "headers": [*scope.get("headers", []), *headers]}
        await client.app(scope, receive, send)

    return TestClient(with_raw_headers).post("/api/v1/auth/refresh")


@pytest.mark.parametrize(
    "headers",
    [
        pytest.param([(b"origin", CUSTOMER_ORIGIN)] * 2, id="identical-origins"),
        pytest.param(
            [(b"origin", CUSTOMER_ORIGIN), (b"origin", ADMIN_ORIGIN)],
            id="different-origins",
        ),
        pytest.param(
            [(b"referer", CUSTOMER_ORIGIN + b"/profile")] * 2,
            id="identical-referers",
        ),
        pytest.param(
            [(b"referer", CUSTOMER_ORIGIN), (b"referer", ADMIN_ORIGIN)],
            id="different-referers",
        ),
        pytest.param(
            [(b"origin", CUSTOMER_ORIGIN), *([(b"referer", CUSTOMER_ORIGIN)] * 2)],
            id="valid-origin-with-repeated-referer",
        ),
        pytest.param(
            [(b"origin", CUSTOMER_ORIGIN + b"/"), (b"referer", CUSTOMER_ORIGIN)],
            id="invalid-origin-with-valid-referer",
        ),
        pytest.param(
            [(b"origin", b""), (b"referer", CUSTOMER_ORIGIN)],
            id="empty-origin-with-valid-referer",
        ),
        pytest.param([], id="missing-origin-and-referer"),
        pytest.param(
            [(b"OrIgIn", CUSTOMER_ORIGIN), (b"origin", CUSTOMER_ORIGIN)],
            id="mixed-case-origins",
        ),
        pytest.param(
            [(b"ReFeReR", CUSTOMER_ORIGIN), (b"referer", CUSTOMER_ORIGIN)],
            id="mixed-case-referers",
        ),
        pytest.param(
            [(b"x-portal", b"ADMIN"), *([(b"origin", CUSTOMER_ORIGIN)] * 2)],
            id="forged-portal-and-repeated-origin",
        ),
        pytest.param(
            [(b"origin", CUSTOMER_ORIGIN + b"," + ADMIN_ORIGIN)],
            id="combined-origins",
        ),
        pytest.param(
            [(b"referer", CUSTOMER_ORIGIN + b"/," + ADMIN_ORIGIN)],
            id="combined-referers",
        ),
        pytest.param([(b"referer", b"http://[bad")], id="malformed-referer"),
    ],
)
def test_refresh_rejects_ambiguous_raw_headers_before_session_handling(
    portal_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    headers: list[tuple[bytes, bytes]],
) -> None:
    def unexpected_session_handling(*args, **kwargs):
        pytest.fail("Rejected portal headers reached cookie or token handling")

    monkeypatch.setattr(auth_router, "read_refresh_cookie", unexpected_session_handling)
    monkeypatch.setattr(repository, "get_refresh_by_hash", unexpected_session_handling)
    monkeypatch.setattr(repository, "claim_refresh_token", unexpected_session_handling)
    monkeypatch.setattr(repository, "revoke_token_family", unexpected_session_handling)
    response = _post_raw_refresh(
        portal_client,
        [*headers, (b"cookie", b"homeassist_customer_refresh=test-token")],
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "csrf_failed"
    assert "data" not in response.json()
    assert "access_token" not in response.text
    assert "set-cookie" not in response.headers


def test_refresh_rejects_origin_mapped_to_multiple_portals(
    portal_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        get_settings(), "admin_portal_origin", CUSTOMER_ORIGIN.decode("ascii")
    )
    response = _post_raw_refresh(portal_client, [(b"origin", CUSTOMER_ORIGIN)])
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "csrf_failed"
    assert "set-cookie" not in response.headers


@pytest.mark.parametrize(
    "header",
    [
        pytest.param((b"origin", CUSTOMER_ORIGIN), id="single-origin"),
        pytest.param((b"referer", CUSTOMER_ORIGIN + b"/profile"), id="single-referer"),
        pytest.param((b"OrIgIn", CUSTOMER_ORIGIN), id="single-mixed-case-origin"),
    ],
)
def test_refresh_accepts_single_recognized_raw_header(
    portal_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    header: tuple[bytes, bytes],
) -> None:
    def refresh(db, *, raw_refresh, purpose, **kwargs):
        assert raw_refresh == "test-token"
        assert purpose == OtpPurpose.CUSTOMER_LOGIN
        return {"data": {"access_token": "test-access"}}, "test-successor"

    monkeypatch.setattr(auth_router, "refresh_session", refresh)
    response = _post_raw_refresh(
        portal_client, [header, (b"cookie", b"homeassist_customer_refresh=test-token")]
    )
    assert response.status_code == 200
    assert response.json()["data"]["access_token"] == "test-access"
    assert response.cookies[COOKIE_NAMES[OtpPurpose.CUSTOMER_LOGIN]] == "test-successor"


@pytest.fixture()
def portal_client(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    from app.main import app

    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: Session())
    return client


@pytest.mark.parametrize("origin", [None, "https://untrusted.example"])
def test_refresh_requires_a_recognized_portal(portal_client: TestClient, origin: str | None) -> None:
    headers = {} if origin is None else {"Origin": origin}
    assert portal_client.post("/api/v1/auth/refresh", headers=headers).status_code == 403


@pytest.mark.parametrize(
    ("request_portal", "stored_portal"),
    [(left, right) for left in PORTALS for right in PORTALS if left != right],
)
def test_refresh_rejects_cross_portal_cookie_and_purpose(
    portal_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    request_portal: OtpPurpose,
    stored_portal: OtpPurpose,
) -> None:
    origin = f"http://localhost:{5173 + PORTALS.index(request_portal)}"
    headers = {"Origin": origin, "X-Portal": stored_portal.value}
    lookups = []

    def lookup(*args, **kwargs):
        lookups.append(True)
        return RefreshToken(auth_purpose=stored_portal.value)

    monkeypatch.setattr(repository, "get_refresh_by_hash", lookup)
    portal_client.cookies.set(COOKIE_NAMES[stored_portal], "test-token")
    response = portal_client.post("/api/v1/auth/refresh", headers=headers)
    assert response.status_code == 401
    assert not lookups
    assert "set-cookie" not in response.headers

    portal_client.cookies.set(COOKIE_NAMES[request_portal], "test-token")
    response = portal_client.post("/api/v1/auth/refresh", headers=headers)
    assert response.status_code == 401
    assert lookups == [True]
    assert "set-cookie" not in response.headers


@pytest.mark.parametrize("purpose", PORTALS)
def test_portal_login_and_rotation_preserve_purpose(
    client: TestClient, require_integration: None, purpose: OtpPurpose
) -> None:
    phone = f"+9198{random.randint(10000000, 99999999)}"
    if purpose != OtpPurpose.CUSTOMER_LOGIN:
        role = RoleSlug.ADMIN if purpose == OtpPurpose.ADMIN_LOGIN else RoleSlug.PROFESSIONAL
        with get_session_factory()() as db:
            user = users.create_user(db, phone_number=phone)
            users.ensure_user_role(db, user=user, role_slug=role)
            db.commit()

    headers = {"Origin": f"http://localhost:{5173 + PORTALS.index(purpose)}"}
    body = {"phone_number": phone, "purpose": purpose.value}
    request = client.post("/api/v1/auth/otp/request", json=body, headers=headers)
    assert request.status_code == 200
    verified = client.post(
        "/api/v1/auth/otp/verify",
        json={**body, "otp": request.json()["data"]["debug_otp"]},
        headers=headers,
    )
    assert verified.status_code == 200
    assert verified.cookies.get(COOKIE_NAMES[purpose])

    if purpose == OtpPurpose.ADMIN_LOGIN:
        with TestClient(client.app) as customer:
            customer.cookies.update(client.cookies)
            denied = customer.post(
                "/api/v1/auth/refresh", headers={"Origin": "http://localhost:5173"}
            )
            assert denied.status_code == 401
            assert "set-cookie" not in denied.headers

    rotated = client.post("/api/v1/auth/refresh", headers=headers)
    assert rotated.status_code == 200
    assert rotated.cookies.get(COOKIE_NAMES[purpose]) != verified.cookies.get(COOKIE_NAMES[purpose])
    assert decode_access_token(rotated.json()["data"]["access_token"])["purpose"] == purpose.value
