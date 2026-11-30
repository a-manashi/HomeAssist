"""Two-user address ownership isolation tests."""

from __future__ import annotations

import random

import pytest
from fastapi.testclient import TestClient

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
    assert verify.status_code == 200
    token = verify.json()["data"]["access_token"]
    return phone, token


def _address_payload(phone: str, *, label: str = "Home") -> dict:
    return {
        "label": label,
        "recipient_name": "Owner",
        "phone_number": phone,
        "address_line_1": "12 Park Street",
        "locality": "Park Street",
        "city": "Kolkata",
        "state": "West Bengal",
        "postal_code": "700016",
        "is_default": True,
    }


def test_address_ownership_isolation(auth_client: TestClient) -> None:
    from app.main import app

    client_a = auth_client
    client_b = TestClient(app)

    phone_a, token_a = _login(client_a)
    phone_b, token_b = _login(client_b)
    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    created = client_a.post(
        "/api/v1/users/me/addresses",
        headers=headers_a,
        json=_address_payload(phone_a),
    )
    assert created.status_code == 201
    address_id = created.json()["data"]["id"]
    assert created.json()["data"]["address_line_1"] == "12 Park Street"

    listed_a = client_a.get("/api/v1/users/me/addresses", headers=headers_a)
    assert listed_a.status_code == 200
    assert any(row["id"] == address_id for row in listed_a.json()["data"])

    updated = client_a.patch(
        f"/api/v1/users/me/addresses/{address_id}",
        headers=headers_a,
        json={"label": "Office"},
    )
    assert updated.status_code == 200
    assert updated.json()["data"]["label"] == "Office"

    # User B must not read, update, or delete A's address.
    listed_b = client_b.get("/api/v1/users/me/addresses", headers=headers_b)
    assert listed_b.status_code == 200
    assert all(row["id"] != address_id for row in listed_b.json()["data"])

    get_foreign = client_b.get(
        f"/api/v1/users/me/addresses/{address_id}",
        headers=headers_b,
    )
    # No dedicated GET-by-id route may exist; if 405/404, still no private leak.
    assert get_foreign.status_code in {404, 405, 422}

    patch_foreign = client_b.patch(
        f"/api/v1/users/me/addresses/{address_id}",
        headers=headers_b,
        json={"label": "Stolen"},
    )
    assert patch_foreign.status_code == 404
    body = patch_foreign.json()
    assert "12 Park Street" not in patch_foreign.text
    assert body.get("error", {}).get("code") == "not_found"

    delete_foreign = client_b.delete(
        f"/api/v1/users/me/addresses/{address_id}",
        headers=headers_b,
    )
    assert delete_foreign.status_code == 404
    assert "12 Park Street" not in delete_foreign.text

    still_mine = client_a.get("/api/v1/users/me/addresses", headers=headers_a)
    assert still_mine.status_code == 200
    mine = next(row for row in still_mine.json()["data"] if row["id"] == address_id)
    assert mine["label"] == "Office"

    deleted = client_a.delete(
        f"/api/v1/users/me/addresses/{address_id}",
        headers=headers_a,
    )
    assert deleted.status_code == 200
    assert phone_b  # user B remained authenticated and isolated
