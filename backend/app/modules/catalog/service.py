"""Catalogue application services."""

from __future__ import annotations

import re
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AppError, NotFoundError
from app.modules.auth import repository as auth_repo
from app.modules.catalog import pricing as pricing_engine
from app.modules.catalog import repository as catalog_repo
from app.modules.catalog.constants import ACTIVATION_SLOT_ACTIVE, PricingModel
from app.modules.catalog.models import (
    Service,
    ServiceAddon,
    ServiceArea,
    ServiceCategory,
    ServicePricing,
    ServiceSubcategory,
    ServiceVariant,
)
from app.modules.catalog.schemas import (
    AddonCreateIn,
    AddonUpdateIn,
    AreaCreateIn,
    AreaUpdateIn,
    CategoryCreateIn,
    CategoryUpdateIn,
    PricingCreateIn,
    PricingEstimateIn,
    PricingUpdateIn,
    ServiceCreateIn,
    ServiceUpdateIn,
    SubcategoryCreateIn,
    SubcategoryUpdateIn,
    VariantCreateIn,
    VariantUpdateIn,
    envelope,
)
from app.modules.catalog.serializers import (
    addon_out,
    area_out,
    category_out,
    pricing_out,
    service_detail_out,
    service_list_out,
    subcategory_out,
    variant_out,
)
from app.modules.users.models import User

_SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def _validate_slug(slug: str) -> None:
    if not _SLUG_RE.match(slug):
        raise AppError(
            "Slug must be lowercase alphanumeric with hyphens",
            code="invalid_slug",
            status_code=400,
        )


def _audit(
    db: Session,
    *,
    actor: User,
    action: str,
    target: str,
) -> None:
    auth_repo.add_login_event(
        db,
        phone_number=actor.phone_number,
        event_type=action,
        success=True,
        user_id=actor.id,
        failure_reason=None,
        ip_address=None,
        user_agent=f"catalog:{target}",
    )


def _integrity(exc: IntegrityError, message: str = "Conflict") -> AppError:
    return AppError(
        message,
        code="conflict",
        status_code=409,
        details={"cause": str(exc.orig)},
    )


# ---- Public ----


def list_public_categories(
    db: Session, *, page: int = 1, page_size: int = 50
) -> dict[str, Any]:
    rows, total = catalog_repo.list_categories(
        db, active_only=True, page=page, page_size=page_size
    )
    return envelope(
        [category_out(r) for r in rows],
        meta={"page": page, "page_size": page_size, "total": total},
    )


def get_public_category(db: Session, slug: str) -> dict[str, Any]:
    row = catalog_repo.get_category_by_slug(db, slug)
    if row is None or not row.is_active:
        raise NotFoundError("Category not found")
    return envelope(category_out(row))


def list_public_subcategories(
    db: Session,
    *,
    category_slug: str,
    page: int = 1,
    page_size: int = 50,
) -> dict[str, Any]:
    category = catalog_repo.get_category_by_slug(db, category_slug)
    if category is None or not category.is_active:
        raise NotFoundError("Category not found")
    rows, total = catalog_repo.list_subcategories(
        db,
        category_id=category.id,
        active_only=True,
        page=page,
        page_size=page_size,
    )
    return envelope(
        [subcategory_out(r) for r in rows],
        meta={"page": page, "page_size": page_size, "total": total},
    )


def get_public_subcategory(db: Session, slug: str) -> dict[str, Any]:
    row = catalog_repo.get_subcategory_by_slug(db, slug)
    if row is None or not row.is_active or not row.category.is_active:
        raise NotFoundError("Subcategory not found")
    return envelope(subcategory_out(row))


def list_public_services(
    db: Session,
    *,
    category: str | None = None,
    subcategory: str | None = None,
    area: str | None = None,
    q: str | None = None,
    featured: bool = False,
    page: int = 1,
    page_size: int = 20,
) -> dict[str, Any]:
    category_id = None
    subcategory_id = None
    area_id = None
    area_slug = None
    if category:
        cat = catalog_repo.get_category_by_slug(db, category)
        if cat is None or not cat.is_active:
            raise NotFoundError("Category not found")
        category_id = cat.id
    if subcategory:
        sub = catalog_repo.get_subcategory_by_slug(db, subcategory)
        if sub is None or not sub.is_active:
            raise NotFoundError("Subcategory not found")
        subcategory_id = sub.id
    if area:
        if area.isdigit():
            area_id = int(area)
        else:
            area_slug = area
    rows, total = catalog_repo.list_services(
        db,
        category_id=category_id,
        subcategory_id=subcategory_id,
        area_id=area_id,
        area_slug=area_slug,
        q=q,
        featured_only=featured,
        public_only=True,
        page=page,
        page_size=page_size,
    )
    return envelope(
        [service_list_out(db, r) for r in rows],
        meta={"page": page, "page_size": page_size, "total": total},
    )


def get_public_service(db: Session, slug: str) -> dict[str, Any]:
    row = catalog_repo.get_service_by_slug(db, slug)
    if row is None:
        raise NotFoundError("Service not found")
    sub = row.subcategory
    cat = sub.category if sub else None
    if (
        not row.is_active
        or not row.is_published
        or sub is None
        or not sub.is_active
        or cat is None
        or not cat.is_active
    ):
        raise NotFoundError("Service not found")
    return envelope(service_detail_out(db, row, admin=False))


def list_public_areas(db: Session) -> dict[str, Any]:
    rows, total = catalog_repo.list_areas(db, active_only=True, page=1, page_size=200)
    return envelope([area_out(r) for r in rows], meta={"total": total})


def estimate(db: Session, body: PricingEstimateIn) -> dict[str, Any]:
    result = pricing_engine.estimate_price(
        db,
        service_id=body.service_id,
        variant_id=body.variant_id,
        addon_ids=body.addon_ids,
        duration_minutes=body.duration_minutes,
        require_public=True,
    )
    return envelope(result)


# ---- Admin categories ----


def admin_list_categories(
    db: Session,
    *,
    q: str | None,
    active: bool | None,
    page: int,
    page_size: int,
) -> dict[str, Any]:
    rows, total = catalog_repo.list_categories(
        db,
        active=active,
        q=q,
        page=page,
        page_size=page_size,
    )
    return envelope(
        [category_out(r) for r in rows],
        meta={"page": page, "page_size": page_size, "total": total},
    )


def admin_create_category(
    db: Session,
    *,
    actor: User,
    body: CategoryCreateIn,
) -> dict[str, Any]:
    _validate_slug(body.slug)
    row = ServiceCategory(**body.model_dump())
    db.add(row)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise _integrity(exc, "Category name or slug already exists") from exc
    _audit(
        db,
        actor=actor,
        action="catalog_category_created",
        target=f"category:{row.id}",
    )
    db.commit()
    db.refresh(row)
    return envelope(category_out(row))


def admin_get_category(db: Session, category_id: int) -> dict[str, Any]:
    row = catalog_repo.get_category(db, category_id)
    if row is None:
        raise NotFoundError("Category not found")
    return envelope(category_out(row))


def admin_update_category(
    db: Session,
    *,
    actor: User,
    category_id: int,
    body: CategoryUpdateIn,
) -> dict[str, Any]:
    row = catalog_repo.get_category(db, category_id)
    if row is None:
        raise NotFoundError("Category not found")
    data = body.model_dump(exclude_unset=True)
    if "slug" in data and data["slug"]:
        _validate_slug(data["slug"])
    for key, value in data.items():
        setattr(row, key, value)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise _integrity(exc, "Category name or slug already exists") from exc
    _audit(
        db,
        actor=actor,
        action="catalog_category_updated",
        target=f"category:{row.id}",
    )
    db.commit()
    db.refresh(row)
    return envelope(category_out(row))


def admin_delete_category(
    db: Session,
    *,
    actor: User,
    category_id: int,
) -> dict[str, Any]:
    row = catalog_repo.get_category(db, category_id)
    if row is None:
        raise NotFoundError("Category not found")
    if catalog_repo.count_services_in_category(db, category_id) > 0:
        row.is_active = False
        _audit(
            db,
            actor=actor,
            action="catalog_category_deactivated",
            target=f"category:{row.id}",
        )
        db.commit()
        return envelope({"deactivated": True, "id": row.id})
    db.delete(row)
    _audit(
        db,
        actor=actor,
        action="catalog_category_deleted",
        target=f"category:{category_id}",
    )
    db.commit()
    return envelope({"deleted": True, "id": category_id})


# ---- Admin subcategories / services (abbreviated pattern continues) ----


def admin_list_subcategories(
    db: Session,
    *,
    category_id: int | None,
    q: str | None,
    page: int,
    page_size: int,
) -> dict[str, Any]:
    rows, total = catalog_repo.list_subcategories(
        db, category_id=category_id, q=q, page=page, page_size=page_size
    )
    return envelope(
        [subcategory_out(r) for r in rows],
        meta={"page": page, "page_size": page_size, "total": total},
    )


def admin_create_subcategory(
    db: Session,
    *,
    actor: User,
    body: SubcategoryCreateIn,
) -> dict[str, Any]:
    _validate_slug(body.slug)
    if catalog_repo.get_category(db, body.category_id) is None:
        raise AppError("Invalid category", code="invalid_category", status_code=400)
    row = ServiceSubcategory(**body.model_dump())
    db.add(row)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise _integrity(exc, "Subcategory slug already exists in category") from exc
    _audit(
        db,
        actor=actor,
        action="catalog_subcategory_created",
        target=f"subcategory:{row.id}",
    )
    db.commit()
    loaded = catalog_repo.get_subcategory(db, row.id)
    assert loaded is not None
    return envelope(subcategory_out(loaded))


def admin_update_subcategory(
    db: Session,
    *,
    actor: User,
    subcategory_id: int,
    body: SubcategoryUpdateIn,
) -> dict[str, Any]:
    row = catalog_repo.get_subcategory(db, subcategory_id)
    if row is None:
        raise NotFoundError("Subcategory not found")
    data = body.model_dump(exclude_unset=True)
    if "slug" in data and data["slug"]:
        _validate_slug(data["slug"])
    if "category_id" in data and data["category_id"] is not None:
        if catalog_repo.get_category(db, data["category_id"]) is None:
            raise AppError("Invalid category", code="invalid_category", status_code=400)
    for key, value in data.items():
        setattr(row, key, value)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise _integrity(exc, "Subcategory slug conflict") from exc
    _audit(
        db,
        actor=actor,
        action="catalog_subcategory_updated",
        target=f"subcategory:{row.id}",
    )
    db.commit()
    loaded = catalog_repo.get_subcategory(db, row.id)
    assert loaded is not None
    return envelope(subcategory_out(loaded))


def admin_delete_subcategory(
    db: Session,
    *,
    actor: User,
    subcategory_id: int,
) -> dict[str, Any]:
    row = catalog_repo.get_subcategory(db, subcategory_id)
    if row is None:
        raise NotFoundError("Subcategory not found")
    if catalog_repo.count_services_in_subcategory(db, subcategory_id) > 0:
        row.is_active = False
        _audit(
            db,
            actor=actor,
            action="catalog_subcategory_deactivated",
            target=f"subcategory:{row.id}",
        )
        db.commit()
        return envelope({"deactivated": True, "id": row.id})
    db.delete(row)
    _audit(
        db,
        actor=actor,
        action="catalog_subcategory_deleted",
        target=f"subcategory:{subcategory_id}",
    )
    db.commit()
    return envelope({"deleted": True, "id": subcategory_id})


def _service_has_usable_pricing(db: Session, service: Service) -> bool:
    """True when service-level or any active variant has active pricing.

    Uses locking reads so concurrent transactions that already hold the
    service ``FOR UPDATE`` lock observe the latest committed pricing rows
    under MySQL REPEATABLE READ (non-locking SELECTs would keep a stale
    snapshot established before the lock wait).
    """
    if (
        catalog_repo.get_active_pricing_for_service(
            db, service.id, for_update=True
        )
        is not None
    ):
        return True
    variants = list(
        db.scalars(
            select(ServiceVariant)
            .where(
                ServiceVariant.service_id == service.id,
                ServiceVariant.is_active.is_(True),
            )
            .with_for_update()
        )
    )
    for variant in variants:
        if (
            catalog_repo.get_active_pricing_for_variant(
                db, variant.id, for_update=True
            )
            is not None
        ):
            return True
    return False


def _assert_publishable(db: Session, service: Service) -> None:
    # Prefer the locked row's DB value after refresh; fall back to attribute.
    if not _service_is_published_locked(db, int(service.id)):
        return
    if not _service_has_usable_pricing(db, service):
        raise AppError(
            "Cannot publish service without an active pricing configuration",
            code="pricing_required",
            status_code=400,
        )
    if not service.available_everywhere:
        from app.modules.catalog.models import ServiceAreaService

        count = db.scalar(
            select(func.count())
            .select_from(ServiceAreaService)
            .join(ServiceArea)
            .where(
                ServiceAreaService.service_id == service.id,
                ServiceArea.is_active.is_(True),
            )
        )
        if not count:
            raise AppError(
                "Published services must be available everywhere or linked "
                "to at least one active service area",
                code="area_required",
                status_code=400,
            )


def _service_is_published_locked(db: Session, service_id: int) -> bool:
    """Read ``is_published`` under the held service lock (ignore ORM cache)."""
    published = db.scalar(
        select(Service.is_published)
        .where(Service.id == service_id)
        .with_for_update()
    )
    return bool(published)


def _assert_published_keeps_pricing(db: Session, service: Service | None) -> None:
    """Reject mutations that would leave a published service without pricing.

    Publication state is re-read from MySQL under the service lock so an
    identity-map ``Service`` loaded before a lock wait cannot skip the guard.
    """
    if service is None:
        return
    if not _service_is_published_locked(db, int(service.id)):
        return
    if not _service_has_usable_pricing(db, service):
        raise AppError(
            "Published services require at least one active pricing configuration",
            code="pricing_required",
            status_code=400,
        )


def _require_locked_service(db: Session, service_id: int) -> Service:
    """Lock the service row (SELECT … FOR UPDATE) before child mutations."""
    row = catalog_repo.lock_service_for_update(db, service_id)
    if row is None:
        raise NotFoundError("Service not found")
    return row


def _service_id_for_pricing_row(db: Session, row: ServicePricing) -> int | None:
    if row.service_id is not None:
        return int(row.service_id)
    if row.variant_id is not None:
        variant = catalog_repo.get_variant(db, row.variant_id)
        if variant is not None:
            return int(variant.service_id)
    return None


def _resolve_pricing_target_service_id(
    db: Session,
    *,
    service_id: int | None,
    variant_id: int | None,
) -> int:
    if service_id is not None:
        if catalog_repo.get_service(db, service_id) is None:
            raise AppError("Invalid service", code="invalid_service", status_code=400)
        return service_id
    if variant_id is not None:
        variant = catalog_repo.get_variant(db, variant_id)
        if variant is None:
            raise AppError("Invalid variant", code="invalid_variant", status_code=400)
        return int(variant.service_id)
    raise AppError(
        "Pricing requires service_id or variant_id",
        code="invalid_pricing_target",
        status_code=400,
    )


def _validate_pricing_row_fields(row: ServicePricing) -> None:
    try:
        model = PricingModel(row.pricing_model)
    except ValueError as exc:
        raise AppError(
            "Invalid pricing model",
            code="invalid_pricing_config",
            status_code=400,
        ) from exc
    if model in {PricingModel.FIXED, PricingModel.STARTING_FROM}:
        if row.amount is None:
            raise AppError(
                f"{model.value} pricing requires amount",
                code="invalid_pricing_config",
                status_code=400,
            )
    if model == PricingModel.HOURLY:
        if row.hourly_rate is None:
            raise AppError(
                "HOURLY pricing requires hourly_rate",
                code="invalid_pricing_config",
                status_code=400,
            )
        if row.min_duration_minutes is None or row.billing_increment_minutes is None:
            raise AppError(
                "HOURLY pricing requires min_duration_minutes and "
                "billing_increment_minutes",
                code="invalid_pricing_config",
                status_code=400,
            )
        if row.billing_increment_minutes < 1:
            raise AppError(
                "Invalid billing increment",
                code="invalid_pricing_config",
                status_code=400,
            )


def admin_list_services(
    db: Session,
    *,
    category_id: int | None,
    subcategory_id: int | None,
    q: str | None,
    page: int,
    page_size: int,
) -> dict[str, Any]:
    rows, total = catalog_repo.list_services(
        db,
        category_id=category_id,
        subcategory_id=subcategory_id,
        q=q,
        public_only=False,
        page=page,
        page_size=page_size,
    )
    return envelope(
        [service_list_out(db, r) for r in rows],
        meta={"page": page, "page_size": page_size, "total": total},
    )


def admin_create_service(
    db: Session,
    *,
    actor: User,
    body: ServiceCreateIn,
) -> dict[str, Any]:
    _validate_slug(body.slug)
    if catalog_repo.get_subcategory(db, body.subcategory_id) is None:
        raise AppError(
            "Invalid subcategory",
            code="invalid_subcategory",
            status_code=400,
        )
    payload = body.model_dump(exclude={"area_ids", "gallery_urls"})
    row = Service(**payload)
    db.add(row)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise _integrity(exc, "Service slug already exists") from exc
    if body.area_ids:
        for area_id in body.area_ids:
            if catalog_repo.get_area(db, area_id) is None:
                raise AppError(
                    "Invalid service area",
                    code="invalid_area",
                    status_code=400,
                )
        catalog_repo.replace_service_areas(db, row, body.area_ids)
    if body.gallery_urls:
        catalog_repo.replace_gallery(db, row, body.gallery_urls)
    _assert_publishable(db, row)
    _audit(
        db,
        actor=actor,
        action="catalog_service_created",
        target=f"service:{row.id}",
    )
    db.commit()
    loaded = catalog_repo.get_service(db, row.id)
    assert loaded is not None
    return envelope(service_detail_out(db, loaded, admin=True))


def admin_get_service(db: Session, service_id: int) -> dict[str, Any]:
    row = catalog_repo.get_service(db, service_id)
    if row is None:
        raise NotFoundError("Service not found")
    return envelope(service_detail_out(db, row, admin=True))


def admin_update_service(
    db: Session,
    *,
    actor: User,
    service_id: int,
    body: ServiceUpdateIn,
) -> dict[str, Any]:
    from app.modules.catalog.media import to_stored_media_path

    row = _require_locked_service(db, service_id)
    data = body.model_dump(exclude_unset=True, exclude={"area_ids", "gallery_urls"})
    if "slug" in data and data["slug"]:
        _validate_slug(data["slug"])
    if "subcategory_id" in data and data["subcategory_id"] is not None:
        if catalog_repo.get_subcategory(db, data["subcategory_id"]) is None:
            raise AppError(
                "Invalid subcategory",
                code="invalid_subcategory",
                status_code=400,
            )
    if "main_image_url" in data and data["main_image_url"]:
        data["main_image_url"] = to_stored_media_path(data["main_image_url"])
    for key, value in data.items():
        setattr(row, key, value)
    if body.area_ids is not None:
        for area_id in body.area_ids:
            if catalog_repo.get_area(db, area_id) is None:
                raise AppError(
                    "Invalid service area",
                    code="invalid_area",
                    status_code=400,
                )
        catalog_repo.replace_service_areas(db, row, body.area_ids)
    if body.gallery_urls is not None:
        stored_gallery = [to_stored_media_path(u) for u in body.gallery_urls]
        catalog_repo.replace_gallery(db, row, stored_gallery)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise _integrity(exc, "Service slug conflict") from exc
    _assert_publishable(db, row)
    _audit(
        db,
        actor=actor,
        action="catalog_service_updated",
        target=f"service:{row.id}",
    )
    db.commit()
    loaded = catalog_repo.get_service(db, row.id)
    assert loaded is not None
    return envelope(service_detail_out(db, loaded, admin=True))


def admin_delete_service(
    db: Session,
    *,
    actor: User,
    service_id: int,
) -> dict[str, Any]:
    row = catalog_repo.get_service(db, service_id)
    if row is None:
        raise NotFoundError("Service not found")
    row.is_active = False
    row.is_published = False
    _audit(
        db,
        actor=actor,
        action="catalog_service_deactivated",
        target=f"service:{row.id}",
    )
    db.commit()
    return envelope({"deactivated": True, "id": row.id})


def admin_create_variant(
    db: Session,
    *,
    actor: User,
    body: VariantCreateIn,
) -> dict[str, Any]:
    _require_locked_service(db, body.service_id)
    row = ServiceVariant(**body.model_dump())
    db.add(row)
    db.flush()
    _audit(
        db,
        actor=actor,
        action="catalog_variant_created",
        target=f"variant:{row.id}",
    )
    db.commit()
    db.refresh(row)
    return envelope(variant_out(row))


def admin_update_variant(
    db: Session,
    *,
    actor: User,
    variant_id: int,
    body: VariantUpdateIn,
) -> dict[str, Any]:
    row = catalog_repo.get_variant(db, variant_id)
    if row is None:
        raise NotFoundError("Variant not found")
    service = _require_locked_service(db, row.service_id)
    db.refresh(row)
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    db.flush()
    try:
        _assert_published_keeps_pricing(db, service)
    except AppError:
        db.rollback()
        raise
    _audit(
        db,
        actor=actor,
        action="catalog_variant_updated",
        target=f"variant:{row.id}",
    )
    db.commit()
    db.refresh(row)
    return envelope(variant_out(row))


def admin_delete_variant(
    db: Session,
    *,
    actor: User,
    variant_id: int,
) -> dict[str, Any]:
    row = catalog_repo.get_variant(db, variant_id)
    if row is None:
        raise NotFoundError("Variant not found")
    service = _require_locked_service(db, row.service_id)
    db.refresh(row)
    row.is_active = False
    db.flush()
    try:
        _assert_published_keeps_pricing(db, service)
    except AppError:
        db.rollback()
        raise
    _audit(
        db,
        actor=actor,
        action="catalog_variant_deactivated",
        target=f"variant:{row.id}",
    )
    db.commit()
    return envelope({"deactivated": True, "id": row.id})


def admin_create_addon(
    db: Session,
    *,
    actor: User,
    body: AddonCreateIn,
) -> dict[str, Any]:
    if catalog_repo.get_service(db, body.service_id) is None:
        raise AppError("Invalid service", code="invalid_service", status_code=400)
    row = ServiceAddon(**body.model_dump())
    db.add(row)
    db.flush()
    _audit(
        db,
        actor=actor,
        action="catalog_addon_created",
        target=f"addon:{row.id}",
    )
    db.commit()
    db.refresh(row)
    return envelope(addon_out(row))


def admin_update_addon(
    db: Session,
    *,
    actor: User,
    addon_id: int,
    body: AddonUpdateIn,
) -> dict[str, Any]:
    row = catalog_repo.get_addon(db, addon_id)
    if row is None:
        raise NotFoundError("Add-on not found")
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    _audit(
        db,
        actor=actor,
        action="catalog_addon_updated",
        target=f"addon:{row.id}",
    )
    db.commit()
    db.refresh(row)
    return envelope(addon_out(row))


def admin_delete_addon(db: Session, *, actor: User, addon_id: int) -> dict[str, Any]:
    row = catalog_repo.get_addon(db, addon_id)
    if row is None:
        raise NotFoundError("Add-on not found")
    row.is_active = False
    _audit(
        db,
        actor=actor,
        action="catalog_addon_deactivated",
        target=f"addon:{row.id}",
    )
    db.commit()
    return envelope({"deactivated": True, "id": row.id})


def admin_list_addons(
    db: Session,
    *,
    service_id: int | None,
    page: int,
    page_size: int,
) -> dict[str, Any]:
    if service_id is not None:
        rows = catalog_repo.list_addons_for_service(db, service_id)
        total = len(rows)
        start = (page - 1) * page_size
        rows = rows[start : start + page_size]
    else:
        from sqlalchemy import func, select

        total = int(db.scalar(select(func.count()).select_from(ServiceAddon)) or 0)
        rows = list(
            db.scalars(
                select(ServiceAddon)
                .order_by(ServiceAddon.id.desc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
        )
    return envelope(
        [addon_out(r) for r in rows],
        meta={"page": page, "page_size": page_size, "total": total},
    )


def admin_create_pricing(
    db: Session,
    *,
    actor: User,
    body: PricingCreateIn,
) -> dict[str, Any]:
    service_id = _resolve_pricing_target_service_id(
        db,
        service_id=body.service_id,
        variant_id=body.variant_id,
    )
    _require_locked_service(db, service_id)
    if body.variant_id is not None:
        if catalog_repo.get_variant(db, body.variant_id) is None:
            raise AppError(
                "Invalid variant",
                code="invalid_variant",
                status_code=400,
            )
    data = body.model_dump()
    data["pricing_model"] = body.pricing_model.value
    data["activation_slot"] = ACTIVATION_SLOT_ACTIVE if body.is_active else None
    row = ServicePricing(**data)
    _validate_pricing_row_fields(row)
    db.add(row)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise _integrity(
            exc,
            "An active pricing configuration already exists for this target",
        ) from exc
    _audit(
        db,
        actor=actor,
        action="catalog_pricing_created",
        target=f"pricing:{row.id}",
    )
    db.commit()
    db.refresh(row)
    return envelope(pricing_out(row))


def admin_update_pricing(
    db: Session,
    *,
    actor: User,
    pricing_id: int,
    body: PricingUpdateIn,
) -> dict[str, Any]:
    row = catalog_repo.get_pricing(db, pricing_id)
    if row is None:
        raise NotFoundError("Pricing configuration not found")
    parent_service_id = _service_id_for_pricing_row(db, row)
    if parent_service_id is None:
        raise AppError(
            "Pricing is not linked to a service",
            code="invalid_pricing_target",
            status_code=400,
        )
    service = _require_locked_service(db, parent_service_id)
    db.refresh(row)
    data = body.model_dump(exclude_unset=True)
    if "pricing_model" in data and data["pricing_model"] is not None:
        data["pricing_model"] = data["pricing_model"].value
    for key, value in data.items():
        setattr(row, key, value)
    if "is_active" in data:
        row.activation_slot = ACTIVATION_SLOT_ACTIVE if row.is_active else None
    _validate_pricing_row_fields(row)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise _integrity(
            exc,
            "An active pricing configuration already exists for this target",
        ) from exc

    try:
        _assert_published_keeps_pricing(db, service)
    except AppError:
        db.rollback()
        raise

    _audit(
        db,
        actor=actor,
        action="catalog_pricing_updated",
        target=f"pricing:{row.id}",
    )
    db.commit()
    db.refresh(row)
    return envelope(pricing_out(row))


def admin_list_pricing(
    db: Session,
    *,
    service_id: int | None,
    variant_id: int | None,
    page: int,
    page_size: int,
) -> dict[str, Any]:
    rows, total = catalog_repo.list_pricing(
        db,
        service_id=service_id,
        variant_id=variant_id,
        page=page,
        page_size=page_size,
    )
    return envelope(
        [pricing_out(r) for r in rows],
        meta={"page": page, "page_size": page_size, "total": total},
    )


def admin_list_areas(
    db: Session,
    *,
    page: int,
    page_size: int,
) -> dict[str, Any]:
    rows, total = catalog_repo.list_areas(db, page=page, page_size=page_size)
    return envelope(
        [area_out(r) for r in rows],
        meta={"page": page, "page_size": page_size, "total": total},
    )


def admin_create_area(
    db: Session,
    *,
    actor: User,
    body: AreaCreateIn,
) -> dict[str, Any]:
    _validate_slug(body.slug)
    row = ServiceArea(**body.model_dump())
    db.add(row)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise _integrity(exc, "Service area slug already exists") from exc
    _audit(
        db,
        actor=actor,
        action="catalog_area_created",
        target=f"area:{row.id}",
    )
    db.commit()
    db.refresh(row)
    return envelope(area_out(row))


def admin_update_area(
    db: Session,
    *,
    actor: User,
    area_id: int,
    body: AreaUpdateIn,
) -> dict[str, Any]:
    row = catalog_repo.get_area(db, area_id)
    if row is None:
        raise NotFoundError("Service area not found")
    data = body.model_dump(exclude_unset=True)
    if "slug" in data and data["slug"]:
        _validate_slug(data["slug"])
    for key, value in data.items():
        setattr(row, key, value)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise _integrity(exc, "Service area slug conflict") from exc
    _audit(
        db,
        actor=actor,
        action="catalog_area_updated",
        target=f"area:{row.id}",
    )
    db.commit()
    db.refresh(row)
    return envelope(area_out(row))


def admin_delete_area(db: Session, *, actor: User, area_id: int) -> dict[str, Any]:
    row = catalog_repo.get_area(db, area_id)
    if row is None:
        raise NotFoundError("Service area not found")
    row.is_active = False
    _audit(
        db,
        actor=actor,
        action="catalog_area_deactivated",
        target=f"area:{row.id}",
    )
    db.commit()
    return envelope({"deactivated": True, "id": row.id})
