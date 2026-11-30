"""Admin catalogue management API routes."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.session import get_db
from app.modules.auth.constants import RoleSlug
from app.modules.auth.dependencies import require_privileged_roles
from app.modules.catalog import service as catalog_service
from app.modules.catalog.media import public_media_url, save_catalog_image
from app.modules.catalog.schemas import (
    AddonCreateIn,
    AddonUpdateIn,
    AreaCreateIn,
    AreaUpdateIn,
    CategoryCreateIn,
    CategoryUpdateIn,
    PricingCreateIn,
    PricingUpdateIn,
    ServiceCreateIn,
    ServiceUpdateIn,
    SubcategoryCreateIn,
    SubcategoryUpdateIn,
    VariantCreateIn,
    VariantUpdateIn,
    envelope,
)
from app.modules.users.models import User

router = APIRouter(prefix="/admin/catalog", tags=["admin-catalog"])

AdminUser = Annotated[
    User,
    Depends(require_privileged_roles(RoleSlug.ADMIN, RoleSlug.SUPER_ADMIN)),
]


@router.post("/media")
async def upload_media(
    actor: AdminUser,
    file: UploadFile = File(...),
) -> dict[str, Any]:
    settings = get_settings()
    relative = await save_catalog_image(file, settings=settings)
    return envelope(
        {
            # Relative path for persistence; public_url for immediate preview.
            "url": relative,
            "public_url": public_media_url(relative, settings=settings),
            "uploaded_by": actor.id,
        }
    )


@router.get("/categories")
def list_categories(
    db: Annotated[Session, Depends(get_db)],
    _: AdminUser,
    q: str | None = None,
    active: bool | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
) -> dict[str, Any]:
    return catalog_service.admin_list_categories(
        db, q=q, active=active, page=page, page_size=page_size
    )


@router.post("/categories")
def create_category(
    body: CategoryCreateIn,
    db: Annotated[Session, Depends(get_db)],
    actor: AdminUser,
) -> dict[str, Any]:
    return catalog_service.admin_create_category(db, actor=actor, body=body)


@router.get("/categories/{category_id}")
def get_category(
    category_id: int,
    db: Annotated[Session, Depends(get_db)],
    _: AdminUser,
) -> dict[str, Any]:
    return catalog_service.admin_get_category(db, category_id)


@router.patch("/categories/{category_id}")
def update_category(
    category_id: int,
    body: CategoryUpdateIn,
    db: Annotated[Session, Depends(get_db)],
    actor: AdminUser,
) -> dict[str, Any]:
    return catalog_service.admin_update_category(
        db, actor=actor, category_id=category_id, body=body
    )


@router.delete("/categories/{category_id}")
def delete_category(
    category_id: int,
    db: Annotated[Session, Depends(get_db)],
    actor: AdminUser,
) -> dict[str, Any]:
    return catalog_service.admin_delete_category(
        db, actor=actor, category_id=category_id
    )


@router.get("/subcategories")
def list_subcategories(
    db: Annotated[Session, Depends(get_db)],
    _: AdminUser,
    category_id: int | None = None,
    q: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
) -> dict[str, Any]:
    return catalog_service.admin_list_subcategories(
        db,
        category_id=category_id,
        q=q,
        page=page,
        page_size=page_size,
    )


@router.post("/subcategories")
def create_subcategory(
    body: SubcategoryCreateIn,
    db: Annotated[Session, Depends(get_db)],
    actor: AdminUser,
) -> dict[str, Any]:
    return catalog_service.admin_create_subcategory(db, actor=actor, body=body)


@router.patch("/subcategories/{subcategory_id}")
def update_subcategory(
    subcategory_id: int,
    body: SubcategoryUpdateIn,
    db: Annotated[Session, Depends(get_db)],
    actor: AdminUser,
) -> dict[str, Any]:
    return catalog_service.admin_update_subcategory(
        db, actor=actor, subcategory_id=subcategory_id, body=body
    )


@router.delete("/subcategories/{subcategory_id}")
def delete_subcategory(
    subcategory_id: int,
    db: Annotated[Session, Depends(get_db)],
    actor: AdminUser,
) -> dict[str, Any]:
    return catalog_service.admin_delete_subcategory(
        db, actor=actor, subcategory_id=subcategory_id
    )


@router.get("/services")
def list_services(
    db: Annotated[Session, Depends(get_db)],
    _: AdminUser,
    category_id: int | None = None,
    subcategory_id: int | None = None,
    q: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> dict[str, Any]:
    return catalog_service.admin_list_services(
        db,
        category_id=category_id,
        subcategory_id=subcategory_id,
        q=q,
        page=page,
        page_size=page_size,
    )


@router.post("/services")
def create_service(
    body: ServiceCreateIn,
    db: Annotated[Session, Depends(get_db)],
    actor: AdminUser,
) -> dict[str, Any]:
    return catalog_service.admin_create_service(db, actor=actor, body=body)


@router.get("/services/{service_id}")
def get_service(
    service_id: int,
    db: Annotated[Session, Depends(get_db)],
    _: AdminUser,
) -> dict[str, Any]:
    return catalog_service.admin_get_service(db, service_id)


@router.patch("/services/{service_id}")
def update_service(
    service_id: int,
    body: ServiceUpdateIn,
    db: Annotated[Session, Depends(get_db)],
    actor: AdminUser,
) -> dict[str, Any]:
    return catalog_service.admin_update_service(
        db, actor=actor, service_id=service_id, body=body
    )


@router.delete("/services/{service_id}")
def delete_service(
    service_id: int,
    db: Annotated[Session, Depends(get_db)],
    actor: AdminUser,
) -> dict[str, Any]:
    return catalog_service.admin_delete_service(db, actor=actor, service_id=service_id)


@router.post("/variants")
def create_variant(
    body: VariantCreateIn,
    db: Annotated[Session, Depends(get_db)],
    actor: AdminUser,
) -> dict[str, Any]:
    return catalog_service.admin_create_variant(db, actor=actor, body=body)


@router.patch("/variants/{variant_id}")
def update_variant(
    variant_id: int,
    body: VariantUpdateIn,
    db: Annotated[Session, Depends(get_db)],
    actor: AdminUser,
) -> dict[str, Any]:
    return catalog_service.admin_update_variant(
        db, actor=actor, variant_id=variant_id, body=body
    )


@router.delete("/variants/{variant_id}")
def delete_variant(
    variant_id: int,
    db: Annotated[Session, Depends(get_db)],
    actor: AdminUser,
) -> dict[str, Any]:
    return catalog_service.admin_delete_variant(db, actor=actor, variant_id=variant_id)


@router.get("/addons")
def list_addons(
    db: Annotated[Session, Depends(get_db)],
    _: AdminUser,
    service_id: int | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
) -> dict[str, Any]:
    return catalog_service.admin_list_addons(
        db, service_id=service_id, page=page, page_size=page_size
    )


@router.post("/addons")
def create_addon(
    body: AddonCreateIn,
    db: Annotated[Session, Depends(get_db)],
    actor: AdminUser,
) -> dict[str, Any]:
    return catalog_service.admin_create_addon(db, actor=actor, body=body)


@router.patch("/addons/{addon_id}")
def update_addon(
    addon_id: int,
    body: AddonUpdateIn,
    db: Annotated[Session, Depends(get_db)],
    actor: AdminUser,
) -> dict[str, Any]:
    return catalog_service.admin_update_addon(
        db, actor=actor, addon_id=addon_id, body=body
    )


@router.delete("/addons/{addon_id}")
def delete_addon(
    addon_id: int,
    db: Annotated[Session, Depends(get_db)],
    actor: AdminUser,
) -> dict[str, Any]:
    return catalog_service.admin_delete_addon(db, actor=actor, addon_id=addon_id)


@router.get("/pricing")
def list_pricing(
    db: Annotated[Session, Depends(get_db)],
    _: AdminUser,
    service_id: int | None = None,
    variant_id: int | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
) -> dict[str, Any]:
    return catalog_service.admin_list_pricing(
        db,
        service_id=service_id,
        variant_id=variant_id,
        page=page,
        page_size=page_size,
    )


@router.post("/pricing")
def create_pricing(
    body: PricingCreateIn,
    db: Annotated[Session, Depends(get_db)],
    actor: AdminUser,
) -> dict[str, Any]:
    return catalog_service.admin_create_pricing(db, actor=actor, body=body)


@router.patch("/pricing/{pricing_id}")
def update_pricing(
    pricing_id: int,
    body: PricingUpdateIn,
    db: Annotated[Session, Depends(get_db)],
    actor: AdminUser,
) -> dict[str, Any]:
    return catalog_service.admin_update_pricing(
        db, actor=actor, pricing_id=pricing_id, body=body
    )


@router.get("/areas")
def list_areas(
    db: Annotated[Session, Depends(get_db)],
    _: AdminUser,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
) -> dict[str, Any]:
    return catalog_service.admin_list_areas(db, page=page, page_size=page_size)


@router.post("/areas")
def create_area(
    body: AreaCreateIn,
    db: Annotated[Session, Depends(get_db)],
    actor: AdminUser,
) -> dict[str, Any]:
    return catalog_service.admin_create_area(db, actor=actor, body=body)


@router.patch("/areas/{area_id}")
def update_area(
    area_id: int,
    body: AreaUpdateIn,
    db: Annotated[Session, Depends(get_db)],
    actor: AdminUser,
) -> dict[str, Any]:
    return catalog_service.admin_update_area(
        db, actor=actor, area_id=area_id, body=body
    )


@router.delete("/areas/{area_id}")
def delete_area(
    area_id: int,
    db: Annotated[Session, Depends(get_db)],
    actor: AdminUser,
) -> dict[str, Any]:
    return catalog_service.admin_delete_area(db, actor=actor, area_id=area_id)
