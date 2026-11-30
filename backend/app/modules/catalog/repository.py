"""Catalogue persistence helpers."""

from __future__ import annotations

from typing import Any

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session, selectinload
from sqlalchemy.sql.base import ExecutableOption

from app.modules.catalog.constants import ACTIVATION_SLOT_ACTIVE
from app.modules.catalog.models import (
    Service,
    ServiceAddon,
    ServiceArea,
    ServiceAreaService,
    ServiceCategory,
    ServiceGalleryImage,
    ServicePricing,
    ServiceSubcategory,
    ServiceVariant,
)


def get_category(db: Session, category_id: int) -> ServiceCategory | None:
    return db.get(ServiceCategory, category_id)


def get_category_by_slug(db: Session, slug: str) -> ServiceCategory | None:
    return db.scalar(select(ServiceCategory).where(ServiceCategory.slug == slug))


def list_categories(
    db: Session,
    *,
    active_only: bool = False,
    active: bool | None = None,
    q: str | None = None,
    page: int = 1,
    page_size: int = 50,
) -> tuple[list[ServiceCategory], int]:
    stmt = select(ServiceCategory)
    count_stmt = select(func.count()).select_from(ServiceCategory)
    if active is not None:
        stmt = stmt.where(ServiceCategory.is_active.is_(active))
        count_stmt = count_stmt.where(ServiceCategory.is_active.is_(active))
    elif active_only:
        stmt = stmt.where(ServiceCategory.is_active.is_(True))
        count_stmt = count_stmt.where(ServiceCategory.is_active.is_(True))
    if q:
        like = f"%{q}%"
        stmt = stmt.where(
            or_(ServiceCategory.name.ilike(like), ServiceCategory.slug.ilike(like))
        )
        count_stmt = count_stmt.where(
            or_(ServiceCategory.name.ilike(like), ServiceCategory.slug.ilike(like))
        )
    total = int(db.scalar(count_stmt) or 0)
    rows = list(
        db.scalars(
            stmt.order_by(ServiceCategory.display_order, ServiceCategory.id)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    )
    return rows, total


def get_subcategory(db: Session, subcategory_id: int) -> ServiceSubcategory | None:
    return db.scalar(
        select(ServiceSubcategory)
        .where(ServiceSubcategory.id == subcategory_id)
        .options(selectinload(ServiceSubcategory.category))
    )


def get_subcategory_by_slug(
    db: Session,
    slug: str,
    *,
    category_id: int | None = None,
) -> ServiceSubcategory | None:
    stmt = (
        select(ServiceSubcategory)
        .where(ServiceSubcategory.slug == slug)
        .options(selectinload(ServiceSubcategory.category))
    )
    if category_id is not None:
        stmt = stmt.where(ServiceSubcategory.category_id == category_id)
    return db.scalar(stmt)


def list_subcategories(
    db: Session,
    *,
    category_id: int | None = None,
    active_only: bool = False,
    q: str | None = None,
    page: int = 1,
    page_size: int = 50,
) -> tuple[list[ServiceSubcategory], int]:
    stmt = select(ServiceSubcategory).options(selectinload(ServiceSubcategory.category))
    count_stmt = select(func.count()).select_from(ServiceSubcategory)
    if category_id is not None:
        stmt = stmt.where(ServiceSubcategory.category_id == category_id)
        count_stmt = count_stmt.where(ServiceSubcategory.category_id == category_id)
    if active_only:
        stmt = stmt.where(ServiceSubcategory.is_active.is_(True))
        count_stmt = count_stmt.where(ServiceSubcategory.is_active.is_(True))
    if q:
        like = f"%{q}%"
        stmt = stmt.where(ServiceSubcategory.name.ilike(like))
        count_stmt = count_stmt.where(ServiceSubcategory.name.ilike(like))
    total = int(db.scalar(count_stmt) or 0)
    rows = list(
        db.scalars(
            stmt.order_by(ServiceSubcategory.display_order, ServiceSubcategory.id)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    )
    return rows, total


def _service_load_options() -> tuple[ExecutableOption, ...]:
    return (
        selectinload(Service.subcategory).selectinload(ServiceSubcategory.category),
        selectinload(Service.gallery_images),
        selectinload(Service.variants),
        selectinload(Service.pricing_configs),
        selectinload(Service.addons),
        selectinload(Service.area_links).selectinload(ServiceAreaService.service_area),
    )


def get_service(db: Session, service_id: int) -> Service | None:
    return db.scalar(
        select(Service)
        .where(Service.id == service_id)
        .options(*_service_load_options())
    )


def get_service_by_slug(db: Session, slug: str) -> Service | None:
    return db.scalar(
        select(Service).where(Service.slug == slug).options(*_service_load_options())
    )


def list_services(
    db: Session,
    *,
    category_id: int | None = None,
    subcategory_id: int | None = None,
    area_id: int | None = None,
    area_slug: str | None = None,
    q: str | None = None,
    featured_only: bool = False,
    public_only: bool = False,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[Service], int]:
    """List services with optional public visibility and area rules.

    Public listings always join subcategory → category on FK relationships so
    active-parent filters never introduce a cartesian product.
    """
    stmt = select(Service).options(*_service_load_options())
    count_stmt = select(func.count()).select_from(Service)

    needs_category_tree = public_only or category_id is not None
    if needs_category_tree:
        stmt = stmt.join(
            ServiceSubcategory,
            Service.subcategory_id == ServiceSubcategory.id,
        )
        count_stmt = count_stmt.join(
            ServiceSubcategory,
            Service.subcategory_id == ServiceSubcategory.id,
        )
    if public_only:
        stmt = stmt.join(
            ServiceCategory,
            ServiceSubcategory.category_id == ServiceCategory.id,
        )
        count_stmt = count_stmt.join(
            ServiceCategory,
            ServiceSubcategory.category_id == ServiceCategory.id,
        )
        public_filters = and_(
            Service.is_active.is_(True),
            Service.is_published.is_(True),
            ServiceSubcategory.is_active.is_(True),
            ServiceCategory.is_active.is_(True),
        )
        stmt = stmt.where(public_filters)
        count_stmt = count_stmt.where(public_filters)

        # Everywhere OR linked to an active area (optionally filtered).
        if area_id is not None or area_slug is not None:
            area_filters: list[Any] = [ServiceArea.is_active.is_(True)]
            if area_id is not None:
                area_filters.append(ServiceArea.id == area_id)
            if area_slug is not None:
                area_filters.append(ServiceArea.slug == area_slug)
            linked = (
                select(ServiceAreaService.service_id)
                .join(ServiceArea)
                .where(*area_filters)
            )
            area_clause = or_(
                Service.available_everywhere.is_(True),
                Service.id.in_(linked),
            )
            stmt = stmt.where(area_clause)
            count_stmt = count_stmt.where(area_clause)
        else:
            linked_any = (
                select(ServiceAreaService.service_id)
                .join(ServiceArea)
                .where(ServiceArea.is_active.is_(True))
            )
            area_clause = or_(
                Service.available_everywhere.is_(True),
                Service.id.in_(linked_any),
            )
            stmt = stmt.where(area_clause)
            count_stmt = count_stmt.where(area_clause)

    if subcategory_id is not None:
        stmt = stmt.where(Service.subcategory_id == subcategory_id)
        count_stmt = count_stmt.where(Service.subcategory_id == subcategory_id)
    if category_id is not None:
        stmt = stmt.where(ServiceSubcategory.category_id == category_id)
        count_stmt = count_stmt.where(ServiceSubcategory.category_id == category_id)
    if featured_only:
        stmt = stmt.where(Service.is_featured.is_(True))
        count_stmt = count_stmt.where(Service.is_featured.is_(True))
    if q:
        like = f"%{q}%"
        stmt = stmt.where(
            or_(Service.name.ilike(like), Service.short_description.ilike(like))
        )
        count_stmt = count_stmt.where(
            or_(Service.name.ilike(like), Service.short_description.ilike(like))
        )

    total = int(db.scalar(count_stmt) or 0)
    rows = list(
        db.scalars(
            stmt.order_by(Service.display_order, Service.id)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    )
    return rows, total


def lock_service_for_update(db: Session, service_id: int) -> Service | None:
    """Acquire a row lock on the service for pricing/publishability mutations.

    Callers must acquire this lock before modifying child pricing/variant rows
    so published-service invariants are checked under consistent serialization.

    Under MySQL REPEATABLE READ, a prior consistent read of ``Service`` pins a
    snapshot. ``SELECT … FOR UPDATE`` returns the latest committed row after a
    lock wait; ``populate_existing=True`` applies that row onto the identity-map
    instance. Do **not** follow with ordinary ``Session.refresh()``: refresh
    issues a non-locking SELECT that reverts attributes to the stale snapshot.

    The instance is expired (not expunged) when already loaded so relationships
    stay session-attached while scalar columns are replaced by the locking read.
    """
    cached = db.get(Service, service_id)
    if cached is not None:
        db.expire(cached)

    stmt = (
        select(Service)
        .where(Service.id == service_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return db.scalars(stmt).first()


def get_variant(db: Session, variant_id: int) -> ServiceVariant | None:
    return db.scalar(
        select(ServiceVariant)
        .where(ServiceVariant.id == variant_id)
        .options(
            selectinload(ServiceVariant.service),
            selectinload(ServiceVariant.pricing_configs),
        )
    )


def get_addon(db: Session, addon_id: int) -> ServiceAddon | None:
    return db.get(ServiceAddon, addon_id)


def get_pricing(db: Session, pricing_id: int) -> ServicePricing | None:
    return db.get(ServicePricing, pricing_id)


def get_active_pricing_for_service(
    db: Session,
    service_id: int,
    *,
    for_update: bool = False,
) -> ServicePricing | None:
    stmt = select(ServicePricing).where(
        ServicePricing.service_id == service_id,
        ServicePricing.is_active.is_(True),
        ServicePricing.activation_slot == ACTIVATION_SLOT_ACTIVE,
    )
    if for_update:
        # Locking read so MySQL REPEATABLE READ sees latest committed state
        # after the caller already holds the parent service row lock.
        stmt = stmt.with_for_update()
    return db.scalar(stmt)


def get_active_pricing_for_variant(
    db: Session,
    variant_id: int,
    *,
    for_update: bool = False,
) -> ServicePricing | None:
    stmt = select(ServicePricing).where(
        ServicePricing.variant_id == variant_id,
        ServicePricing.is_active.is_(True),
        ServicePricing.activation_slot == ACTIVATION_SLOT_ACTIVE,
    )
    if for_update:
        stmt = stmt.with_for_update()
    return db.scalar(stmt)


def list_addons_for_service(
    db: Session,
    service_id: int,
    *,
    active_only: bool = False,
) -> list[ServiceAddon]:
    stmt = select(ServiceAddon).where(ServiceAddon.service_id == service_id)
    if active_only:
        stmt = stmt.where(ServiceAddon.is_active.is_(True))
    return list(db.scalars(stmt.order_by(ServiceAddon.display_order, ServiceAddon.id)))


def get_area(db: Session, area_id: int) -> ServiceArea | None:
    return db.get(ServiceArea, area_id)


def get_area_by_slug(db: Session, slug: str) -> ServiceArea | None:
    return db.scalar(select(ServiceArea).where(ServiceArea.slug == slug))


def list_areas(
    db: Session,
    *,
    active_only: bool = False,
    page: int = 1,
    page_size: int = 50,
) -> tuple[list[ServiceArea], int]:
    stmt = select(ServiceArea)
    count_stmt = select(func.count()).select_from(ServiceArea)
    if active_only:
        stmt = stmt.where(ServiceArea.is_active.is_(True))
        count_stmt = count_stmt.where(ServiceArea.is_active.is_(True))
    total = int(db.scalar(count_stmt) or 0)
    rows = list(
        db.scalars(
            stmt.order_by(ServiceArea.name, ServiceArea.id)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    )
    return rows, total


def replace_service_areas(db: Session, service: Service, area_ids: list[int]) -> None:
    service.area_links.clear()
    db.flush()
    for area_id in area_ids:
        service.area_links.append(
            ServiceAreaService(service_id=service.id, service_area_id=area_id)
        )


def replace_gallery(db: Session, service: Service, urls: list[str]) -> None:
    service.gallery_images.clear()
    db.flush()
    for index, url in enumerate(urls):
        service.gallery_images.append(
            ServiceGalleryImage(
                service_id=service.id,
                image_url=url,
                display_order=index,
            )
        )


def count_services_in_category(db: Session, category_id: int) -> int:
    return int(
        db.scalar(
            select(func.count())
            .select_from(Service)
            .join(ServiceSubcategory)
            .where(ServiceSubcategory.category_id == category_id)
        )
        or 0
    )


def count_services_in_subcategory(db: Session, subcategory_id: int) -> int:
    return int(
        db.scalar(
            select(func.count())
            .select_from(Service)
            .where(Service.subcategory_id == subcategory_id)
        )
        or 0
    )


def list_pricing(
    db: Session,
    *,
    service_id: int | None = None,
    variant_id: int | None = None,
    page: int = 1,
    page_size: int = 50,
) -> tuple[list[ServicePricing], int]:
    stmt = select(ServicePricing)
    count_stmt = select(func.count()).select_from(ServicePricing)
    if service_id is not None:
        stmt = stmt.where(ServicePricing.service_id == service_id)
        count_stmt = count_stmt.where(ServicePricing.service_id == service_id)
    if variant_id is not None:
        stmt = stmt.where(ServicePricing.variant_id == variant_id)
        count_stmt = count_stmt.where(ServicePricing.variant_id == variant_id)
    total = int(db.scalar(count_stmt) or 0)
    rows = list(
        db.scalars(
            stmt.order_by(ServicePricing.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    )
    return rows, total
