"""Catalogue response serializers."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.modules.catalog import pricing as pricing_engine
from app.modules.catalog.models import (
    Service,
    ServiceAddon,
    ServiceArea,
    ServiceCategory,
    ServicePricing,
    ServiceSubcategory,
    ServiceVariant,
)
from app.modules.catalog.schemas import serialize_money


def category_out(row: ServiceCategory) -> dict[str, Any]:
    from app.modules.catalog.media import public_media_url

    return {
        "id": row.id,
        "name": row.name,
        "slug": row.slug,
        "short_description": row.short_description,
        "long_description": row.long_description,
        "icon": row.icon,
        "image_url": public_media_url(row.image_url),
        "display_order": row.display_order,
        "is_active": row.is_active,
        "seo_title": row.seo_title,
        "seo_description": row.seo_description,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "updated_at": row.updated_at.isoformat() if row.updated_at else None,
    }


def subcategory_out(row: ServiceSubcategory) -> dict[str, Any]:
    from app.modules.catalog.media import public_media_url

    return {
        "id": row.id,
        "category_id": row.category_id,
        "category_slug": row.category.slug if row.category else None,
        "category_name": row.category.name if row.category else None,
        "name": row.name,
        "slug": row.slug,
        "description": row.description,
        "icon": row.icon,
        "image_url": public_media_url(row.image_url),
        "display_order": row.display_order,
        "is_active": row.is_active,
        "seo_title": row.seo_title,
        "seo_description": row.seo_description,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "updated_at": row.updated_at.isoformat() if row.updated_at else None,
    }


def variant_out(row: ServiceVariant, *, db: Session | None = None) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": row.id,
        "service_id": row.service_id,
        "name": row.name,
        "description": row.description,
        "display_order": row.display_order,
        "estimated_duration_value": row.estimated_duration_value,
        "estimated_duration_unit": row.estimated_duration_unit,
        "is_active": row.is_active,
        "active_pricing_model": None,
    }
    if db is not None:
        from app.modules.catalog import repository as catalog_repo

        pricing = catalog_repo.get_active_pricing_for_variant(db, row.id)
        if pricing is not None:
            data["active_pricing_model"] = pricing.pricing_model
    return data


def addon_out(row: ServiceAddon) -> dict[str, Any]:
    return {
        "id": row.id,
        "service_id": row.service_id,
        "name": row.name,
        "description": row.description,
        "price": serialize_money(row.price),
        "display_order": row.display_order,
        "is_active": row.is_active,
    }


def pricing_out(row: ServicePricing) -> dict[str, Any]:
    return {
        "id": row.id,
        "service_id": row.service_id,
        "variant_id": row.variant_id,
        "pricing_model": row.pricing_model,
        "amount": serialize_money(row.amount),
        "hourly_rate": serialize_money(row.hourly_rate),
        "min_duration_minutes": row.min_duration_minutes,
        "billing_increment_minutes": row.billing_increment_minutes,
        "inspection_fee": serialize_money(row.inspection_fee),
        "inspection_fee_credited": row.inspection_fee_credited,
        "explanation": row.explanation,
        "currency": row.currency,
        "is_active": row.is_active,
    }


def area_out(row: ServiceArea) -> dict[str, Any]:
    return {
        "id": row.id,
        "name": row.name,
        "slug": row.slug,
        "city": row.city,
        "state": row.state,
        "country": row.country,
        "postal_code": row.postal_code,
        "is_active": row.is_active,
    }


def service_list_out(db: Session, row: Service) -> dict[str, Any]:
    from app.modules.catalog.media import public_media_url

    sub = row.subcategory
    cat = sub.category if sub else None
    return {
        "id": row.id,
        "name": row.name,
        "slug": row.slug,
        "short_description": row.short_description,
        "main_image_url": public_media_url(row.main_image_url),
        "category": (
            {"id": cat.id, "name": cat.name, "slug": cat.slug} if cat else None
        ),
        "subcategory": (
            {"id": sub.id, "name": sub.name, "slug": sub.slug} if sub else None
        ),
        "estimated_duration_value": row.estimated_duration_value,
        "estimated_duration_unit": row.estimated_duration_unit,
        "is_featured": row.is_featured,
        "is_active": row.is_active,
        "is_published": row.is_published,
        "pricing": pricing_engine.pricing_display_for_service(db, row),
    }


def service_detail_out(
    db: Session, row: Service, *, admin: bool = False
) -> dict[str, Any]:
    from app.modules.catalog import repository as catalog_repo
    from app.modules.catalog.media import public_media_url

    data = service_list_out(db, row)
    service_level = catalog_repo.get_active_pricing_for_service(db, row.id)
    data.update(
        {
            "detailed_description": row.detailed_description,
            "what_is_included": row.what_is_included,
            "what_is_excluded": row.what_is_excluded,
            "preparation_instructions": row.preparation_instructions,
            "display_order": row.display_order,
            "available_everywhere": row.available_everywhere,
            "seo_title": row.seo_title,
            "seo_description": row.seo_description,
            # Service-level only — never a variant display-price fallback.
            "service_level_pricing_model": (
                service_level.pricing_model if service_level is not None else None
            ),
            "gallery": [
                {
                    "id": g.id,
                    "image_url": public_media_url(g.image_url),
                    "alt_text": g.alt_text,
                    "display_order": g.display_order,
                }
                for g in row.gallery_images
            ],
            "variants": [
                variant_out(v, db=db)
                for v in row.variants
                if admin or v.is_active
            ],
            "addons": [
                addon_out(a)
                for a in row.addons
                if admin or a.is_active
            ],
            "areas": [
                area_out(link.service_area)
                for link in row.area_links
                if link.service_area is not None
                and (admin or link.service_area.is_active)
            ],
            "pricing_configs": (
                [pricing_out(p) for p in row.pricing_configs] if admin else None
            ),
        }
    )
    if not admin:
        data.pop("pricing_configs", None)
        data.pop("is_active", None)
        data.pop("is_published", None)
    return data
