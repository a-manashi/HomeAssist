"""Unit/integration tests for catalogue pricing engine."""

from __future__ import annotations

import random
from decimal import Decimal

import pytest
from app.core.exceptions import AppError
from app.database.session import get_session_factory
from app.modules.catalog.constants import ACTIVATION_SLOT_ACTIVE, PricingModel
from app.modules.catalog.models import (
    Service,
    ServiceAddon,
    ServiceCategory,
    ServicePricing,
    ServiceSubcategory,
)
from app.modules.catalog.pricing import estimate_price


@pytest.fixture()
def db_session(require_integration: None):
    db = get_session_factory()()
    try:
        yield db
    finally:
        db.rollback()
        db.close()


def _uniq() -> str:
    return str(random.randint(100000, 999999))


def _service_with_pricing(db, *, model: PricingModel, **kwargs) -> Service:
    token = _uniq()
    cat = ServiceCategory(
        name=f"Cat-{model.value}-{token}",
        slug=f"cat-{model.value.lower()}-{token}",
        is_active=True,
    )
    db.add(cat)
    db.flush()
    sub = ServiceSubcategory(
        category_id=cat.id,
        name="Sub",
        slug=f"sub-{model.value.lower()}-{token}",
        is_active=True,
    )
    db.add(sub)
    db.flush()
    svc = Service(
        subcategory_id=sub.id,
        name=f"Svc {model.value}",
        slug=f"svc-{model.value.lower()}-{token}",
        is_active=True,
        is_published=True,
        available_everywhere=True,
    )
    db.add(svc)
    db.flush()
    pricing = ServicePricing(
        service_id=svc.id,
        pricing_model=model.value,
        currency="INR",
        is_active=True,
        activation_slot=ACTIVATION_SLOT_ACTIVE,
        **kwargs,
    )
    db.add(pricing)
    db.flush()
    return svc


def test_fixed_pricing_and_addons(db_session) -> None:
    svc = _service_with_pricing(
        db_session,
        model=PricingModel.FIXED,
        amount=Decimal("500.00"),
    )
    addon = ServiceAddon(
        service_id=svc.id,
        name="Extra",
        price=Decimal("50.00"),
        is_active=True,
    )
    db_session.add(addon)
    db_session.flush()

    result = estimate_price(
        db_session,
        service_id=svc.id,
        addon_ids=[addon.id],
        require_public=True,
    )
    assert result["pricing_model"] == "FIXED"
    assert result["is_final"] is True
    assert result["estimated_subtotal"] == "550.00"


def test_starting_from_is_indicative(db_session) -> None:
    svc = _service_with_pricing(
        db_session,
        model=PricingModel.STARTING_FROM,
        amount=Decimal("299.00"),
    )
    result = estimate_price(db_session, service_id=svc.id)
    assert result["is_final"] is False
    assert result["estimated_subtotal"] == "299.00"


def test_hourly_billing_increment(db_session) -> None:
    svc = _service_with_pricing(
        db_session,
        model=PricingModel.HOURLY,
        hourly_rate=Decimal("240.00"),
        min_duration_minutes=60,
        billing_increment_minutes=30,
    )
    result = estimate_price(
        db_session,
        service_id=svc.id,
        duration_minutes=61,
    )
    assert result["duration"]["billable_minutes"] == 90
    assert result["estimated_subtotal"] == "360.00"
    assert result["is_final"] is False


def test_hourly_requires_duration(db_session) -> None:
    svc = _service_with_pricing(
        db_session,
        model=PricingModel.HOURLY,
        hourly_rate=Decimal("100.00"),
        min_duration_minutes=60,
        billing_increment_minutes=30,
    )
    with pytest.raises(AppError) as exc:
        estimate_price(db_session, service_id=svc.id)
    assert exc.value.code == "duration_required"


def test_inspection_based_without_invented_final(db_session) -> None:
    svc = _service_with_pricing(
        db_session,
        model=PricingModel.INSPECTION_BASED,
        inspection_fee=Decimal("199.00"),
        inspection_fee_credited=True,
    )
    result = estimate_price(db_session, service_id=svc.id)
    assert result["is_final"] is False
    assert result["base_price"] == "199.00"
    assert result["inspection_fee"] == "199.00"
    assert result["inspection_fee_credited"] is True
    assert result["inspection_fee_credit_note"]
    assert "credited" in result["inspection_fee_credit_note"].lower()
    # Credit is booking-time only — estimate still shows fee + add-ons, not net-of-credit.
    assert result["estimated_subtotal"] == "199.00"


def test_inspection_fee_not_credited_messaging(db_session) -> None:
    svc = _service_with_pricing(
        db_session,
        model=PricingModel.INSPECTION_BASED,
        inspection_fee=Decimal("150.00"),
        inspection_fee_credited=False,
    )
    result = estimate_price(db_session, service_id=svc.id)
    assert result["inspection_fee_credited"] is False
    assert "not credited" in result["inspection_fee_credit_note"].lower()


def test_variant_hourly_requires_duration(db_session) -> None:
    from app.modules.catalog.models import ServiceVariant

    svc = _service_with_pricing(
        db_session,
        model=PricingModel.FIXED,
        amount=Decimal("500.00"),
    )
    variant = ServiceVariant(
        service_id=svc.id,
        name="Hourly option",
        is_active=True,
        display_order=1,
    )
    db_session.add(variant)
    db_session.flush()
    db_session.add(
        ServicePricing(
            variant_id=variant.id,
            pricing_model=PricingModel.HOURLY.value,
            hourly_rate=Decimal("200.00"),
            min_duration_minutes=60,
            billing_increment_minutes=30,
            currency="INR",
            is_active=True,
            activation_slot=ACTIVATION_SLOT_ACTIVE,
        )
    )
    db_session.flush()
    with pytest.raises(AppError) as exc:
        estimate_price(db_session, service_id=svc.id, variant_id=variant.id)
    assert exc.value.code == "duration_required"
    result = estimate_price(
        db_session,
        service_id=svc.id,
        variant_id=variant.id,
        duration_minutes=60,
    )
    assert result["pricing_model"] == "HOURLY"
    assert result["pricing_source"] == "variant"
    assert result["is_final"] is False


def test_rejects_duplicate_addons(db_session) -> None:
    svc = _service_with_pricing(
        db_session,
        model=PricingModel.FIXED,
        amount=Decimal("100.00"),
    )
    addon = ServiceAddon(
        service_id=svc.id,
        name="Dup",
        price=Decimal("10.00"),
        is_active=True,
    )
    db_session.add(addon)
    db_session.flush()
    with pytest.raises(AppError) as exc:
        estimate_price(
            db_session,
            service_id=svc.id,
            addon_ids=[addon.id, addon.id],
        )
    assert exc.value.code == "duplicate_addons"


def test_negative_price_rejected_at_schema() -> None:
    from app.modules.catalog.schemas import AddonCreateIn
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        AddonCreateIn(service_id=1, name="Bad", price=Decimal("-1.00"))
