"""MySQL concurrency tests for published-service pricing invariants.

Uses real InnoDB row locks (SELECT … FOR UPDATE) via separate sessions /
TestClient transactions — locking is not mocked.
"""

from __future__ import annotations

import random
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from app.cli.create_superadmin import main as create_superadmin
from app.core.exceptions import AppError
from app.database.session import get_session_factory
from app.modules.catalog import repository as catalog_repo
from app.modules.catalog import service as catalog_service
from app.modules.catalog.schemas import (
    PricingUpdateIn,
    ServiceUpdateIn,
    VariantUpdateIn,
)
from app.modules.users.models import User
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.exc import OperationalError

ADMIN_ORIGIN = "http://localhost:5175"


@pytest.fixture()
def auth_client(client: TestClient, require_integration: None) -> TestClient:
    return client


def _phone() -> str:
    return f"+9198{random.randint(10000000, 99999999)}"


def _admin_headers(client: TestClient) -> tuple[dict[str, str], str]:
    phone = _phone()
    assert create_superadmin(["--phone", phone, "--name", "Lock Admin"]) == 0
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
    return (
        {
            "Authorization": f"Bearer {token}",
            "Origin": ADMIN_ORIGIN,
            "X-Real-IP": ip,
        },
        phone,
    )


def _actor_for_phone(phone: str) -> User:
    db = get_session_factory()()
    try:
        user = db.scalar(select(User).where(User.phone_number == phone))
        assert user is not None
        # Detach for use on other sessions via id reload.
        db.expunge(user)
        return user
    finally:
        db.close()


def _published_service_with_two_pricings(
    client: TestClient,
    headers: dict[str, str],
) -> tuple[int, int, int, int]:
    """Return (service_id, service_pricing_id, variant_id, variant_pricing_id)."""
    cats = client.get("/api/v1/admin/catalog/categories", headers=headers)
    category_id = cats.json()["data"][0]["id"]
    token = random.randint(10000, 99999)
    sub = client.post(
        "/api/v1/admin/catalog/subcategories",
        headers=headers,
        json={
            "category_id": category_id,
            "name": f"Lock Sub {token}",
            "slug": f"lock-sub-{token}",
            "is_active": True,
        },
    )
    assert sub.status_code == 200, sub.text
    svc = client.post(
        "/api/v1/admin/catalog/services",
        headers=headers,
        json={
            "subcategory_id": sub.json()["data"]["id"],
            "name": f"Lock Svc {token}",
            "slug": f"lock-svc-{token}",
            "is_active": True,
            "is_published": False,
            "available_everywhere": True,
        },
    )
    assert svc.status_code == 200, svc.text
    service_id = svc.json()["data"]["id"]

    variant = client.post(
        "/api/v1/admin/catalog/variants",
        headers=headers,
        json={
            "service_id": service_id,
            "name": f"Variant {token}",
            "is_active": True,
        },
    )
    assert variant.status_code == 200, variant.text
    variant_id = variant.json()["data"]["id"]

    service_pricing = client.post(
        "/api/v1/admin/catalog/pricing",
        headers=headers,
        json={
            "service_id": service_id,
            "pricing_model": "FIXED",
            "amount": "199.00",
            "is_active": True,
        },
    )
    assert service_pricing.status_code == 200, service_pricing.text

    variant_pricing = client.post(
        "/api/v1/admin/catalog/pricing",
        headers=headers,
        json={
            "variant_id": variant_id,
            "pricing_model": "FIXED",
            "amount": "249.00",
            "is_active": True,
        },
    )
    assert variant_pricing.status_code == 200, variant_pricing.text

    published = client.patch(
        f"/api/v1/admin/catalog/services/{service_id}",
        headers=headers,
        json={"is_published": True},
    )
    assert published.status_code == 200, published.text
    return (
        service_id,
        service_pricing.json()["data"]["id"],
        variant_id,
        variant_pricing.json()["data"]["id"],
    )


def test_lock_service_for_update_blocks_second_session(
    auth_client: TestClient,
) -> None:
    headers, _phone_n = _admin_headers(auth_client)
    service_id, _, _, _ = _published_service_with_two_pricings(auth_client, headers)
    factory = get_session_factory()
    s1 = factory()
    s2 = factory()
    held = threading.Event()
    released = threading.Event()
    outcome: list[str] = []

    try:
        locked = catalog_repo.lock_service_for_update(s1, service_id)
        assert locked is not None
        held.set()

        def contender() -> None:
            held.wait(timeout=5)
            s2.execute(text("SET SESSION innodb_lock_wait_timeout = 2"))
            try:
                catalog_repo.lock_service_for_update(s2, service_id)
                outcome.append("acquired")
            except OperationalError:
                outcome.append("lock_wait_timeout")
            finally:
                s2.rollback()
                released.set()

        thread = threading.Thread(target=contender)
        thread.start()
        released.wait(timeout=10)
        thread.join(timeout=5)
        assert outcome == ["lock_wait_timeout"]
    finally:
        s1.rollback()
        s1.close()
        s2.close()


def test_concurrent_deactivate_different_pricing_rows(
    auth_client: TestClient,
) -> None:
    headers, phone = _admin_headers(auth_client)
    service_id, sp_id, _variant_id, vp_id = _published_service_with_two_pricings(
        auth_client, headers
    )
    actor = _actor_for_phone(phone)
    barrier = threading.Barrier(2)
    results: list[str] = []
    lock = threading.Lock()

    def deactivate(pricing_id: int) -> None:
        db = get_session_factory()()
        try:
            user = db.get(User, actor.id)
            assert user is not None
            barrier.wait(timeout=10)
            try:
                catalog_service.admin_update_pricing(
                    db,
                    actor=user,
                    pricing_id=pricing_id,
                    body=PricingUpdateIn(is_active=False),
                )
                with lock:
                    results.append("ok")
            except AppError as exc:
                with lock:
                    results.append(exc.code)
        finally:
            db.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(deactivate, [sp_id, vp_id]))

    assert results.count("ok") == 1
    assert results.count("pricing_required") == 1

    db = get_session_factory()()
    try:
        service = catalog_repo.get_service(db, service_id)
        assert service is not None
        assert service.is_published is True
        assert catalog_service._service_has_usable_pricing(db, service) is True
    finally:
        db.close()


def test_concurrent_service_and_variant_pricing_changes(
    auth_client: TestClient,
) -> None:
    headers, phone = _admin_headers(auth_client)
    service_id, sp_id, _variant_id, vp_id = _published_service_with_two_pricings(
        auth_client, headers
    )
    actor = _actor_for_phone(phone)
    barrier = threading.Barrier(2)
    results: list[str] = []
    lock = threading.Lock()

    def mutate_service_pricing() -> None:
        db = get_session_factory()()
        try:
            user = db.get(User, actor.id)
            assert user is not None
            barrier.wait(timeout=10)
            try:
                catalog_service.admin_update_pricing(
                    db,
                    actor=user,
                    pricing_id=sp_id,
                    body=PricingUpdateIn(is_active=False),
                )
                with lock:
                    results.append("service_ok")
            except AppError as exc:
                with lock:
                    results.append(f"service_{exc.code}")
        finally:
            db.close()

    def mutate_variant_pricing() -> None:
        db = get_session_factory()()
        try:
            user = db.get(User, actor.id)
            assert user is not None
            barrier.wait(timeout=10)
            try:
                catalog_service.admin_update_pricing(
                    db,
                    actor=user,
                    pricing_id=vp_id,
                    body=PricingUpdateIn(amount="299.00"),
                )
                with lock:
                    results.append("variant_ok")
            except AppError as exc:
                with lock:
                    results.append(f"variant_{exc.code}")
        finally:
            db.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [
            pool.submit(mutate_service_pricing),
            pool.submit(mutate_variant_pricing),
        ]
        for fut in futures:
            fut.result(timeout=30)

    assert "variant_ok" in results or "service_ok" in results
    db = get_session_factory()()
    try:
        service = catalog_repo.get_service(db, service_id)
        assert service is not None
        assert catalog_service._service_has_usable_pricing(db, service) is True
    finally:
        db.close()


def test_concurrent_pricing_deactivation_and_publication(
    auth_client: TestClient,
) -> None:
    headers, phone = _admin_headers(auth_client)
    cats = auth_client.get("/api/v1/admin/catalog/categories", headers=headers)
    category_id = cats.json()["data"][0]["id"]
    token = random.randint(10000, 99999)
    sub = auth_client.post(
        "/api/v1/admin/catalog/subcategories",
        headers=headers,
        json={
            "category_id": category_id,
            "name": f"Pub Race {token}",
            "slug": f"pub-race-{token}",
            "is_active": True,
        },
    )
    assert sub.status_code == 200, sub.text
    svc = auth_client.post(
        "/api/v1/admin/catalog/services",
        headers=headers,
        json={
            "subcategory_id": sub.json()["data"]["id"],
            "name": f"Pub Race Svc {token}",
            "slug": f"pub-race-svc-{token}",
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
            "amount": "150.00",
            "is_active": True,
        },
    )
    assert pricing.status_code == 200, pricing.text
    pricing_id = pricing.json()["data"]["id"]
    actor = _actor_for_phone(phone)
    barrier = threading.Barrier(2)
    results: list[str] = []
    lock = threading.Lock()

    def deactivate() -> None:
        db = get_session_factory()()
        try:
            user = db.get(User, actor.id)
            assert user is not None
            barrier.wait(timeout=10)
            try:
                catalog_service.admin_update_pricing(
                    db,
                    actor=user,
                    pricing_id=pricing_id,
                    body=PricingUpdateIn(is_active=False),
                )
                with lock:
                    results.append("deactivate_ok")
            except AppError as exc:
                with lock:
                    results.append(f"deactivate_{exc.code}")
        finally:
            db.close()

    def publish() -> None:
        db = get_session_factory()()
        try:
            user = db.get(User, actor.id)
            assert user is not None
            barrier.wait(timeout=10)
            try:
                catalog_service.admin_update_service(
                    db,
                    actor=user,
                    service_id=service_id,
                    body=ServiceUpdateIn(is_published=True),
                )
                with lock:
                    results.append("publish_ok")
            except AppError as exc:
                with lock:
                    results.append(f"publish_{exc.code}")
        finally:
            db.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(deactivate), pool.submit(publish)]
        for fut in futures:
            fut.result(timeout=30)

    # Both must not succeed — that would allow publish-without-pricing races.
    assert not ("deactivate_ok" in results and "publish_ok" in results)
    db = get_session_factory()()
    try:
        service = catalog_repo.get_service(db, service_id)
        assert service is not None
        if service.is_published:
            assert catalog_service._service_has_usable_pricing(db, service) is True
            assert "publish_ok" in results
            assert "deactivate_pricing_required" in results
        else:
            assert "deactivate_ok" in results
            assert "publish_pricing_required" in results
    finally:
        db.close()


def test_concurrent_variant_deactivation_and_pricing_update(
    auth_client: TestClient,
) -> None:
    headers, phone = _admin_headers(auth_client)
    service_id, sp_id, variant_id, vp_id = _published_service_with_two_pricings(
        auth_client, headers
    )
    # Leave only variant pricing usable: deactivate service-level pricing first.
    deactivated = auth_client.patch(
        f"/api/v1/admin/catalog/pricing/{sp_id}",
        headers=headers,
        json={"is_active": False},
    )
    assert deactivated.status_code == 200, deactivated.text

    actor = _actor_for_phone(phone)
    barrier = threading.Barrier(2)
    results: list[str] = []
    lock = threading.Lock()

    def deactivate_variant() -> None:
        db = get_session_factory()()
        try:
            user = db.get(User, actor.id)
            assert user is not None
            barrier.wait(timeout=10)
            try:
                catalog_service.admin_update_variant(
                    db,
                    actor=user,
                    variant_id=variant_id,
                    body=VariantUpdateIn(is_active=False),
                )
                with lock:
                    results.append("variant_ok")
            except AppError as exc:
                with lock:
                    results.append(f"variant_{exc.code}")
        finally:
            db.close()

    def update_pricing() -> None:
        db = get_session_factory()()
        try:
            user = db.get(User, actor.id)
            assert user is not None
            barrier.wait(timeout=10)
            try:
                catalog_service.admin_update_pricing(
                    db,
                    actor=user,
                    pricing_id=vp_id,
                    body=PricingUpdateIn(amount="333.00"),
                )
                with lock:
                    results.append("pricing_ok")
            except AppError as exc:
                with lock:
                    results.append(f"pricing_{exc.code}")
        finally:
            db.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [
            pool.submit(deactivate_variant),
            pool.submit(update_pricing),
        ]
        for fut in futures:
            fut.result(timeout=30)

    db = get_session_factory()()
    try:
        service = catalog_repo.get_service(db, service_id)
        assert service is not None
        assert service.is_published is True
        # Either pricing update kept the variant usable and deactivation failed,
        # or deactivation failed for pricing_required — never publishable gap.
        assert catalog_service._service_has_usable_pricing(db, service) is True
        assert "variant_pricing_required" in results or "pricing_ok" in results
    finally:
        db.close()


def test_variant_deactivate_refreshes_stale_parent_after_concurrent_publish(
    auth_client: TestClient,
) -> None:
    """Regression: eager-loaded Service must refresh after FOR UPDATE wait.

    B loads variant+parent while unpublished, then waits on the service lock.
    A publishes and commits. B must see is_published=True and reject
    deactivating the only priced variant.
    """
    headers, phone = _admin_headers(auth_client)
    cats = auth_client.get("/api/v1/admin/catalog/categories", headers=headers)
    category_id = cats.json()["data"][0]["id"]
    token = random.randint(10000, 99999)
    sub = auth_client.post(
        "/api/v1/admin/catalog/subcategories",
        headers=headers,
        json={
            "category_id": category_id,
            "name": f"Stale Sub {token}",
            "slug": f"stale-sub-{token}",
            "is_active": True,
        },
    )
    assert sub.status_code == 200, sub.text
    svc = auth_client.post(
        "/api/v1/admin/catalog/services",
        headers=headers,
        json={
            "subcategory_id": sub.json()["data"]["id"],
            "name": f"Stale Svc {token}",
            "slug": f"stale-svc-{token}",
            "is_active": True,
            "is_published": False,
            "available_everywhere": True,
        },
    )
    assert svc.status_code == 200, svc.text
    service_id = svc.json()["data"]["id"]
    variant = auth_client.post(
        "/api/v1/admin/catalog/variants",
        headers=headers,
        json={
            "service_id": service_id,
            "name": f"Only Variant {token}",
            "is_active": True,
        },
    )
    assert variant.status_code == 200, variant.text
    variant_id = variant.json()["data"]["id"]
    pricing = auth_client.post(
        "/api/v1/admin/catalog/pricing",
        headers=headers,
        json={
            "variant_id": variant_id,
            "pricing_model": "FIXED",
            "amount": "175.00",
            "is_active": True,
        },
    )
    assert pricing.status_code == 200, pricing.text

    actor = _actor_for_phone(phone)
    b_loaded = threading.Event()
    a_locked = threading.Event()
    b_about_to_lock = threading.Event()
    results: list[str] = []
    lock = threading.Lock()

    def txn_a_publish() -> None:
        db = get_session_factory()()
        try:
            assert b_loaded.wait(timeout=10)
            locked = catalog_repo.lock_service_for_update(db, service_id)
            assert locked is not None
            assert locked.is_published is False
            a_locked.set()
            assert b_about_to_lock.wait(timeout=10)
            # Allow B to block on the same service row lock.
            time.sleep(0.35)
            locked.is_published = True
            db.commit()
            with lock:
                results.append("publish_ok")
        finally:
            db.close()

    def txn_b_deactivate_variant() -> None:
        db = get_session_factory()()
        try:
            user = db.get(User, actor.id)
            assert user is not None
            preloaded = catalog_repo.get_variant(db, variant_id)
            assert preloaded is not None
            assert preloaded.service is not None
            assert preloaded.service.is_published is False
            b_loaded.set()
            assert a_locked.wait(timeout=10)
            b_about_to_lock.set()
            try:
                catalog_service.admin_update_variant(
                    db,
                    actor=user,
                    variant_id=variant_id,
                    body=VariantUpdateIn(is_active=False),
                )
                with lock:
                    results.append("deactivate_ok")
            except AppError as exc:
                with lock:
                    results.append(f"deactivate_{exc.code}")
        finally:
            db.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [
            pool.submit(txn_a_publish),
            pool.submit(txn_b_deactivate_variant),
        ]
        for fut in futures:
            fut.result(timeout=30)

    assert results.count("publish_ok") == 1
    assert "deactivate_pricing_required" in results
    assert "deactivate_ok" not in results

    db = get_session_factory()()
    try:
        service = catalog_repo.get_service(db, service_id)
        assert service is not None
        assert service.is_published is True
        assert catalog_service._service_has_usable_pricing(db, service) is True
        variant_row = catalog_repo.get_variant(db, variant_id)
        assert variant_row is not None
        assert variant_row.is_active is True
    finally:
        db.close()


def test_lock_service_for_update_orm_scalars_match_committed_state(
    auth_client: TestClient,
) -> None:
    """Repository helper must return a current attached Service after lock wait.

    Asserts ORM attributes directly (not a separate scalar locking query):
    ``is_published`` and ``available_everywhere`` must match Session A's
    committed values. Relationships must remain session-attached.
    """
    from sqlalchemy import inspect as sa_inspect

    headers, _phone_n = _admin_headers(auth_client)
    cats = auth_client.get("/api/v1/admin/catalog/categories", headers=headers)
    category_id = cats.json()["data"][0]["id"]
    token = random.randint(10000, 99999)
    sub = auth_client.post(
        "/api/v1/admin/catalog/subcategories",
        headers=headers,
        json={
            "category_id": category_id,
            "name": f"ORM Sub {token}",
            "slug": f"orm-sub-{token}",
            "is_active": True,
        },
    )
    assert sub.status_code == 200, sub.text
    svc = auth_client.post(
        "/api/v1/admin/catalog/services",
        headers=headers,
        json={
            "subcategory_id": sub.json()["data"]["id"],
            "name": f"ORM Svc {token}",
            "slug": f"orm-svc-{token}",
            "is_active": True,
            "is_published": False,
            "available_everywhere": True,
        },
    )
    assert svc.status_code == 200, svc.text
    service_id = svc.json()["data"]["id"]
    variant = auth_client.post(
        "/api/v1/admin/catalog/variants",
        headers=headers,
        json={
            "service_id": service_id,
            "name": f"ORM Variant {token}",
            "is_active": True,
        },
    )
    assert variant.status_code == 200, variant.text
    variant_id = variant.json()["data"]["id"]

    b_loaded = threading.Event()
    a_locked = threading.Event()
    b_about_to_lock = threading.Event()
    worker_errors: list[BaseException] = []

    def txn_a_mutate_and_commit() -> None:
        db = get_session_factory()()
        try:
            assert b_loaded.wait(timeout=10)
            locked = catalog_repo.lock_service_for_update(db, service_id)
            assert locked is not None
            assert locked.is_published is False
            assert locked.available_everywhere is True
            a_locked.set()
            assert b_about_to_lock.wait(timeout=10)
            time.sleep(0.35)
            locked.is_published = True
            locked.available_everywhere = False
            db.commit()
        except BaseException as exc:  # noqa: BLE001 — surface in parent thread
            worker_errors.append(exc)
            raise
        finally:
            db.close()

    def txn_b_lock_and_assert_orm() -> None:
        db = get_session_factory()()
        try:
            # Eager-load Service through Variant.service before the lock wait.
            preloaded_variant = catalog_repo.get_variant(db, variant_id)
            assert preloaded_variant is not None
            preloaded_service = preloaded_variant.service
            assert preloaded_service is not None
            assert preloaded_service.is_published is False
            assert preloaded_service.available_everywhere is True
            b_loaded.set()
            assert a_locked.wait(timeout=10)
            b_about_to_lock.set()

            returned = catalog_repo.lock_service_for_update(db, service_id)
            assert returned is not None

            # Authoritative ORM state from the locking read (not a scalar query).
            assert returned.is_published is True
            assert returned.available_everywhere is False

            # Same identity-map instance; still attached and usable.
            assert returned is preloaded_service
            assert sa_inspect(returned).session is db
            assert sa_inspect(returned).detached is False
            assert sa_inspect(preloaded_variant).detached is False
            assert preloaded_variant.service is returned
            assert preloaded_variant.service.is_published is True
            assert preloaded_variant.service.available_everywhere is False

            # Subsequent ORM mutation in the same session must work.
            returned.name = f"{returned.name} locked"
            db.flush()
            db.rollback()
        except BaseException as exc:  # noqa: BLE001 — surface in parent thread
            worker_errors.append(exc)
            raise
        finally:
            db.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [
            pool.submit(txn_a_mutate_and_commit),
            pool.submit(txn_b_lock_and_assert_orm),
        ]
        for fut in futures:
            fut.result(timeout=30)

    assert worker_errors == []

    db = get_session_factory()()
    try:
        final = catalog_repo.get_service(db, service_id)
        assert final is not None
        assert final.is_published is True
        assert final.available_everywhere is False
    finally:
        db.close()
