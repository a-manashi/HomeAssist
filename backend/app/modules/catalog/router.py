"""Public catalogue API routes."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.modules.catalog import service as catalog_service
from app.modules.catalog.schemas import PricingEstimateIn

router = APIRouter(prefix="/catalog", tags=["catalog"])


@router.get("/categories")
def public_categories(
    db: Annotated[Session, Depends(get_db)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
) -> dict[str, Any]:
    return catalog_service.list_public_categories(db, page=page, page_size=page_size)


@router.get("/categories/{slug}")
def public_category(
    slug: str,
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, Any]:
    return catalog_service.get_public_category(db, slug)


@router.get("/categories/{category_slug}/subcategories")
def public_subcategories(
    category_slug: str,
    db: Annotated[Session, Depends(get_db)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
) -> dict[str, Any]:
    return catalog_service.list_public_subcategories(
        db,
        category_slug=category_slug,
        page=page,
        page_size=page_size,
    )


@router.get("/subcategories/{slug}")
def public_subcategory(
    slug: str,
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, Any]:
    return catalog_service.get_public_subcategory(db, slug)


@router.get("/services")
def public_services(
    db: Annotated[Session, Depends(get_db)],
    category: str | None = None,
    subcategory: str | None = None,
    area: str | None = None,
    q: str | None = None,
    featured: bool = False,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> dict[str, Any]:
    return catalog_service.list_public_services(
        db,
        category=category,
        subcategory=subcategory,
        area=area,
        q=q,
        featured=featured,
        page=page,
        page_size=page_size,
    )


@router.get("/services/{slug}")
def public_service(
    slug: str,
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, Any]:
    return catalog_service.get_public_service(db, slug)


@router.get("/featured")
def public_featured(
    db: Annotated[Session, Depends(get_db)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=50),
) -> dict[str, Any]:
    return catalog_service.list_public_services(
        db,
        featured=True,
        page=page,
        page_size=page_size,
    )


@router.get("/search")
def public_search(
    db: Annotated[Session, Depends(get_db)],
    q: str = Query(min_length=1),
    category: str | None = None,
    subcategory: str | None = None,
    area: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> dict[str, Any]:
    return catalog_service.list_public_services(
        db,
        q=q,
        category=category,
        subcategory=subcategory,
        area=area,
        page=page,
        page_size=page_size,
    )


@router.get("/areas")
def public_areas(db: Annotated[Session, Depends(get_db)]) -> dict[str, Any]:
    return catalog_service.list_public_areas(db)


@router.post("/pricing/estimate")
def public_estimate(
    body: PricingEstimateIn,
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, Any]:
    return catalog_service.estimate(db, body)
