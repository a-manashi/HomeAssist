"""Catalogue public/admin API integration tests."""

from __future__ import annotations

import random

import pytest
from app.cli.create_superadmin import main as create_superadmin
from fastapi.testclient import TestClient

ADMIN_ORIGIN = "http://localhost:5175"


@pytest.fixture()
def auth_client(client: TestClient, require_integration: None) -> TestClient:
    return client


def _phone() -> str:
    return f"+9198{random.randint(10000000, 99999999)}"


def _admin_headers(client: TestClient) -> dict[str, str]:
    phone = _phone()
    assert create_superadmin(["--phone", phone, "--name", "Cat Admin"]) == 0
    ip = f"203.0.113.{random.randint(20, 200)}"
    headers = {"X-Real-IP": ip}
    req = client.post(
        "/api/v1/auth/otp/request",
        json={"phone_number": phone, "purpose": "admin_login"},
        headers=headers,
    )
    assert req.status_code == 200, req.text
    otp = req.json()["data"]["debug_otp"]
    verify = client.post(
        "/api/v1/auth/otp/verify",
        json={"phone_number": phone, "purpose": "admin_login", "otp": otp},
        headers=headers,
    )
    assert verify.status_code == 200, verify.text
    token = verify.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}", "Origin": ADMIN_ORIGIN}


def test_public_catalogue_lists_seeded_services(auth_client: TestClient) -> None:
    cats = auth_client.get("/api/v1/catalog/categories")
    assert cats.status_code == 200
    assert cats.json()["success"] is True
    assert len(cats.json()["data"]) >= 1

    services = auth_client.get("/api/v1/catalog/services")
    assert services.status_code == 200
    assert len(services.json()["data"]) >= 1

    featured = auth_client.get("/api/v1/catalog/featured")
    assert featured.status_code == 200

    areas = auth_client.get("/api/v1/catalog/areas")
    assert areas.status_code == 200
    assert len(areas.json()["data"]) >= 1


def test_public_estimate_fixed_service(auth_client: TestClient) -> None:
    detail = auth_client.get("/api/v1/catalog/services/bathroom-deep-cleaning")
    assert detail.status_code == 200, detail.text
    service_id = detail.json()["data"]["id"]
    estimate = auth_client.post(
        "/api/v1/catalog/pricing/estimate",
        json={"service_id": service_id, "addon_ids": []},
    )
    assert estimate.status_code == 200, estimate.text
    body = estimate.json()["data"]
    assert body["pricing_model"] == "FIXED"
    assert body["is_final"] is True
    assert body["estimated_subtotal"] is not None


def test_customer_cannot_mutate_catalog(auth_client: TestClient) -> None:
    phone = _phone()
    ip = f"198.51.100.{random.randint(20, 200)}"
    headers = {"X-Real-IP": ip}
    req = auth_client.post(
        "/api/v1/auth/otp/request",
        json={"phone_number": phone, "purpose": "customer_login"},
        headers=headers,
    )
    otp = req.json()["data"]["debug_otp"]
    verify = auth_client.post(
        "/api/v1/auth/otp/verify",
        json={"phone_number": phone, "purpose": "customer_login", "otp": otp},
        headers=headers,
    )
    token = verify.json()["data"]["access_token"]
    denied = auth_client.post(
        "/api/v1/admin/catalog/categories",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "Hack", "slug": "hack"},
    )
    assert denied.status_code in {401, 403}


def test_admin_category_crud(auth_client: TestClient) -> None:
    headers = _admin_headers(auth_client)
    slug = f"test-cat-{random.randint(1000, 9999)}"
    created = auth_client.post(
        "/api/v1/admin/catalog/categories",
        headers=headers,
        json={"name": f"Test {slug}", "slug": slug, "is_active": True},
    )
    assert created.status_code == 200, created.text
    category_id = created.json()["data"]["id"]

    patched = auth_client.patch(
        f"/api/v1/admin/catalog/categories/{category_id}",
        headers=headers,
        json={"short_description": "Updated"},
    )
    assert patched.status_code == 200
    assert patched.json()["data"]["short_description"] == "Updated"

    deleted = auth_client.delete(
        f"/api/v1/admin/catalog/categories/{category_id}",
        headers=headers,
    )
    assert deleted.status_code == 200


def test_unpublished_not_in_public_list(auth_client: TestClient) -> None:
    headers = _admin_headers(auth_client)
    # Create subcategory under seeded cleaning category
    cats = auth_client.get("/api/v1/admin/catalog/categories", headers=headers)
    category_id = cats.json()["data"][0]["id"]
    sub_slug = f"draft-sub-{random.randint(1000, 9999)}"
    sub = auth_client.post(
        "/api/v1/admin/catalog/subcategories",
        headers=headers,
        json={
            "category_id": category_id,
            "name": "Draft Sub",
            "slug": sub_slug,
            "is_active": True,
        },
    )
    assert sub.status_code == 200, sub.text
    service_slug = f"draft-svc-{random.randint(1000, 9999)}"
    svc = auth_client.post(
        "/api/v1/admin/catalog/services",
        headers=headers,
        json={
            "subcategory_id": sub.json()["data"]["id"],
            "name": "Draft Service",
            "slug": service_slug,
            "is_active": True,
            "is_published": False,
            "available_everywhere": True,
        },
    )
    assert svc.status_code == 200, svc.text
    public = auth_client.get(f"/api/v1/catalog/services/{service_slug}")
    assert public.status_code == 404


def test_category_filter_returns_unique_services(auth_client: TestClient) -> None:
    res = auth_client.get(
        "/api/v1/catalog/services",
        params={"category": "home-cleaning", "page_size": 100},
    )
    assert res.status_code == 200, res.text
    rows = res.json()["data"]
    ids = [row["id"] for row in rows]
    assert len(ids) == len(set(ids))
    assert res.json()["meta"]["total"] == len(ids)
    assert len(ids) >= 1


def test_subcategory_and_area_filters(auth_client: TestClient) -> None:
    areas = auth_client.get("/api/v1/catalog/areas")
    assert areas.status_code == 200
    area_slug = areas.json()["data"][0]["slug"]

    by_sub = auth_client.get(
        "/api/v1/catalog/services",
        params={"subcategory": "bathroom-cleaning"},
    )
    assert by_sub.status_code == 200
    assert by_sub.json()["meta"]["total"] >= 1
    ids = [row["id"] for row in by_sub.json()["data"]]
    assert len(ids) == len(set(ids))

    by_area = auth_client.get(
        "/api/v1/catalog/services",
        params={"category": "home-cleaning", "area": area_slug},
    )
    assert by_area.status_code == 200
    area_ids = [row["id"] for row in by_area.json()["data"]]
    assert len(area_ids) == len(set(area_ids))


def test_empty_category_filter(auth_client: TestClient) -> None:
    res = auth_client.get(
        "/api/v1/catalog/services",
        params={"category": "does-not-exist-xyz"},
    )
    assert res.status_code == 404


def test_professional_cannot_mutate_catalog(auth_client: TestClient) -> None:
    from app.database.session import get_session_factory
    from app.modules.auth.constants import RoleSlug
    from app.modules.users import repository as user_repo

    phone = _phone()
    ip = f"198.51.100.{random.randint(20, 200)}"
    headers = {"X-Real-IP": ip}
    req = auth_client.post(
        "/api/v1/auth/otp/request",
        json={"phone_number": phone, "purpose": "customer_login"},
        headers=headers,
    )
    otp = req.json()["data"]["debug_otp"]
    verify = auth_client.post(
        "/api/v1/auth/otp/verify",
        json={"phone_number": phone, "purpose": "customer_login", "otp": otp},
        headers=headers,
    )
    assert verify.status_code == 200
    token = verify.json()["data"]["access_token"]

    db = get_session_factory()()
    try:
        user = user_repo.get_user_by_phone(db, phone)
        assert user is not None
        user_repo.ensure_user_role(db, user=user, role_slug=RoleSlug.PROFESSIONAL)
        db.commit()
    finally:
        db.close()

    denied = auth_client.post(
        "/api/v1/admin/catalog/categories",
        headers={"Authorization": f"Bearer {token}", "Origin": ADMIN_ORIGIN},
        json={"name": "Pro Hack", "slug": f"pro-hack-{random.randint(1000, 9999)}"},
    )
    assert denied.status_code in {401, 403}


def test_cannot_deactivate_last_pricing_on_published_service(
    auth_client: TestClient,
) -> None:
    headers = _admin_headers(auth_client)
    cats = auth_client.get("/api/v1/admin/catalog/categories", headers=headers)
    category_id = cats.json()["data"][0]["id"]
    token = random.randint(10000, 99999)
    sub = auth_client.post(
        "/api/v1/admin/catalog/subcategories",
        headers=headers,
        json={
            "category_id": category_id,
            "name": f"Pub Sub {token}",
            "slug": f"pub-sub-{token}",
            "is_active": True,
        },
    )
    assert sub.status_code == 200, sub.text
    svc = auth_client.post(
        "/api/v1/admin/catalog/services",
        headers=headers,
        json={
            "subcategory_id": sub.json()["data"]["id"],
            "name": f"Published {token}",
            "slug": f"published-{token}",
            "is_active": True,
            "is_published": False,
            "available_everywhere": True,
        },
    )
    assert svc.status_code == 200, svc.text
    service_id = svc.json()["data"]["id"]
    pricing = auth_client.post(
        "/api/v1/admin/catalog/pricing",
        headers=headers,
        json={
            "service_id": service_id,
            "pricing_model": "FIXED",
            "amount": "299.00",
            "is_active": True,
        },
    )
    assert pricing.status_code == 200, pricing.text
    pricing_id = pricing.json()["data"]["id"]
    published = auth_client.patch(
        f"/api/v1/admin/catalog/services/{service_id}",
        headers=headers,
        json={"is_published": True},
    )
    assert published.status_code == 200, published.text

    deactivated = auth_client.patch(
        f"/api/v1/admin/catalog/pricing/{pricing_id}",
        headers=headers,
        json={"is_active": False},
    )
    assert deactivated.status_code == 400
    assert deactivated.json()["error"]["code"] == "pricing_required"


def test_pricing_patch_rejects_null_amount(auth_client: TestClient) -> None:
    headers = _admin_headers(auth_client)
    detail = auth_client.get("/api/v1/catalog/services/bathroom-deep-cleaning")
    service_id = detail.json()["data"]["id"]
    listed = auth_client.get(
        "/api/v1/admin/catalog/pricing",
        headers=headers,
        params={"service_id": service_id},
    )
    assert listed.status_code == 200
    rows = [r for r in listed.json()["data"] if r["is_active"]]
    if not rows:
        pytest.skip("seeded service has no active admin-visible pricing")
    pricing_id = rows[0]["id"]
    bad = auth_client.patch(
        f"/api/v1/admin/catalog/pricing/{pricing_id}",
        headers=headers,
        json={"amount": None},
    )
    # Either validation rejects or service-layer rejects incomplete FIXED config.
    assert bad.status_code in {400, 422}
