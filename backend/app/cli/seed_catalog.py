"""Idempotent development seed for Phase 3 catalogue demo data.

Usage (Mode B):

  python -m app.cli.seed_catalog

Never run automatically in production. Skips existing slugs.
"""

from __future__ import annotations

import sys
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.session import get_session_factory, reset_engine
from app.modules.catalog import repository as catalog_repo
from app.modules.catalog.constants import ACTIVATION_SLOT_ACTIVE, PricingModel
from app.modules.catalog.models import (
    Service,
    ServiceAddon,
    ServiceArea,
    ServiceAreaService,
    ServiceCategory,
    ServicePricing,
    ServiceSubcategory,
    ServiceVariant,
)


def _ensure_category(
    db: Session, *, name: str, slug: str, order: int
) -> ServiceCategory:
    existing = catalog_repo.get_category_by_slug(db, slug)
    if existing:
        return existing
    row = ServiceCategory(
        name=name,
        slug=slug,
        short_description=f"{name} services in Kolkata",
        display_order=order,
        is_active=True,
        icon="sparkles",
    )
    db.add(row)
    db.flush()
    return row


def _ensure_sub(
    db: Session,
    *,
    category: ServiceCategory,
    name: str,
    slug: str,
    order: int,
) -> ServiceSubcategory:
    existing = catalog_repo.get_subcategory_by_slug(
        db, slug, category_id=category.id
    )
    if existing:
        return existing
    row = ServiceSubcategory(
        category_id=category.id,
        name=name,
        slug=slug,
        description=f"{name} under {category.name}",
        display_order=order,
        is_active=True,
    )
    db.add(row)
    db.flush()
    return row


def _ensure_service(
    db: Session,
    *,
    sub: ServiceSubcategory,
    name: str,
    slug: str,
    featured: bool = False,
    everywhere: bool = False,
) -> Service:
    existing = catalog_repo.get_service_by_slug(db, slug)
    if existing:
        return existing
    row = Service(
        subcategory_id=sub.id,
        name=name,
        slug=slug,
        short_description=f"Professional {name.lower()} for Kolkata homes",
        detailed_description=f"Demo catalogue entry for {name}.",
        what_is_included="Labour, basic supplies",
        what_is_excluded="Spare parts unless listed as add-ons",
        preparation_instructions="Clear the work area before the professional arrives.",
        estimated_duration_value=60,
        estimated_duration_unit="MINUTES",
        is_featured=featured,
        is_active=True,
        is_published=True,
        available_everywhere=everywhere,
        display_order=0,
    )
    db.add(row)
    db.flush()
    return row


def _ensure_fixed_price(db: Session, service: Service, amount: str) -> None:
    if catalog_repo.get_active_pricing_for_service(db, service.id):
        return
    db.add(
        ServicePricing(
            service_id=service.id,
            pricing_model=PricingModel.FIXED.value,
            amount=Decimal(amount),
            currency="INR",
            is_active=True,
            activation_slot=ACTIVATION_SLOT_ACTIVE,
            explanation="Demo fixed price",
        )
    )


def main(argv: list[str] | None = None) -> int:
    _ = argv
    get_settings.cache_clear()
    reset_engine()
    settings = get_settings()
    if settings.is_production:
        print("Refusing to seed catalogue in production", file=sys.stderr)
        return 1

    db = get_session_factory()()
    try:
        areas = []
        for name, slug, pin in [
            ("Park Street", "park-street", "700016"),
            ("Salt Lake", "salt-lake", "700091"),
            ("Ballygunge", "ballygunge", "700019"),
        ]:
            area = catalog_repo.get_area_by_slug(db, slug)
            if area is None:
                area = ServiceArea(
                    name=name,
                    slug=slug,
                    city="Kolkata",
                    state="West Bengal",
                    country="India",
                    postal_code=pin,
                    is_active=True,
                )
                db.add(area)
                db.flush()
            areas.append(area)

        cleaning = _ensure_category(
            db, name="Home Cleaning", slug="home-cleaning", order=1
        )
        electrical = _ensure_category(
            db, name="Electrical Services", slug="electrical-services", order=2
        )
        plumbing = _ensure_category(db, name="Plumbing", slug="plumbing", order=3)
        appliance = _ensure_category(
            db, name="Appliance Repair", slug="appliance-repair", order=4
        )
        pest = _ensure_category(db, name="Pest Control", slug="pest-control", order=5)

        bath = _ensure_sub(
            db,
            category=cleaning,
            name="Bathroom Cleaning",
            slug="bathroom-cleaning",
            order=1,
        )
        full = _ensure_sub(
            db,
            category=cleaning,
            name="Full Home Cleaning",
            slug="full-home-cleaning",
            order=2,
        )
        fan = _ensure_sub(
            db,
            category=electrical,
            name="Fan Installation",
            slug="fan-installation",
            order=1,
        )
        tap = _ensure_sub(
            db, category=plumbing, name="Tap Repair", slug="tap-repair", order=1
        )
        ac = _ensure_sub(
            db, category=appliance, name="AC Repair", slug="ac-repair", order=1
        )
        cockroach = _ensure_sub(
            db,
            category=pest,
            name="Cockroach Control",
            slug="cockroach-control",
            order=1,
        )

        bath_svc = _ensure_service(
            db,
            sub=bath,
            name="Bathroom Deep Cleaning",
            slug="bathroom-deep-cleaning",
            featured=True,
        )
        _ensure_fixed_price(db, bath_svc, "499.00")
        if not bath_svc.variants:
            db.add(
                ServiceVariant(
                    service_id=bath_svc.id,
                    name="Standard Bathroom",
                    display_order=1,
                    is_active=True,
                )
            )
            db.add(
                ServiceVariant(
                    service_id=bath_svc.id,
                    name="Large Bathroom",
                    display_order=2,
                    is_active=True,
                )
            )
        if not bath_svc.addons:
            db.add(
                ServiceAddon(
                    service_id=bath_svc.id,
                    name="Extra toilet",
                    price=Decimal("149.00"),
                    is_active=True,
                )
            )
            db.add(
                ServiceAddon(
                    service_id=bath_svc.id,
                    name="Hard-water stain treatment",
                    price=Decimal("199.00"),
                    is_active=True,
                )
            )

        home_svc = _ensure_service(
            db,
            sub=full,
            name="Full Home Deep Cleaning",
            slug="full-home-deep-cleaning",
            featured=True,
        )
        if catalog_repo.get_active_pricing_for_service(db, home_svc.id) is None:
            db.add(
                ServicePricing(
                    service_id=home_svc.id,
                    pricing_model=PricingModel.STARTING_FROM.value,
                    amount=Decimal("1499.00"),
                    currency="INR",
                    is_active=True,
                    activation_slot=ACTIVATION_SLOT_ACTIVE,
                    explanation="Starting price varies by home size",
                )
            )
        if not home_svc.variants:
            for label, order in [("1 BHK", 1), ("2 BHK", 2), ("3 BHK", 3)]:
                db.add(
                    ServiceVariant(
                        service_id=home_svc.id,
                        name=label,
                        display_order=order,
                        is_active=True,
                    )
                )

        fan_svc = _ensure_service(
            db,
            sub=fan,
            name="Ceiling Fan Installation",
            slug="ceiling-fan-installation",
        )
        if catalog_repo.get_active_pricing_for_service(db, fan_svc.id) is None:
            db.add(
                ServicePricing(
                    service_id=fan_svc.id,
                    pricing_model=PricingModel.HOURLY.value,
                    hourly_rate=Decimal("250.00"),
                    min_duration_minutes=60,
                    billing_increment_minutes=30,
                    currency="INR",
                    is_active=True,
                    activation_slot=ACTIVATION_SLOT_ACTIVE,
                )
            )

        tap_svc = _ensure_service(
            db, sub=tap, name="Kitchen Tap Replacement", slug="kitchen-tap-replacement"
        )
        _ensure_fixed_price(db, tap_svc, "349.00")

        ac_svc = _ensure_service(
            db,
            sub=ac,
            name="AC General Service",
            slug="ac-general-service",
            featured=True,
        )
        if catalog_repo.get_active_pricing_for_service(db, ac_svc.id) is None:
            db.add(
                ServicePricing(
                    service_id=ac_svc.id,
                    pricing_model=PricingModel.INSPECTION_BASED.value,
                    inspection_fee=Decimal("299.00"),
                    inspection_fee_credited=True,
                    currency="INR",
                    is_active=True,
                    activation_slot=ACTIVATION_SLOT_ACTIVE,
                    explanation="Inspection fee credited toward approved repair work",
                )
            )

        pest_svc = _ensure_service(
            db,
            sub=cockroach,
            name="Cockroach Control Visit",
            slug="cockroach-control-visit",
            everywhere=True,
        )
        _ensure_fixed_price(db, pest_svc, "799.00")

        for svc in (bath_svc, home_svc, fan_svc, tap_svc, ac_svc):
            linked = {link.service_area_id for link in svc.area_links}
            for area in areas[:2]:
                if area.id not in linked:
                    db.add(
                        ServiceAreaService(
                            service_id=svc.id,
                            service_area_id=area.id,
                        )
                    )

        db.commit()
        print("Catalogue seed completed (idempotent).")
        return 0
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        print(f"Seed failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
