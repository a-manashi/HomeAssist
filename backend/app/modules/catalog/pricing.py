"""Reusable catalogue pricing engine (Decimal-only)."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.modules.catalog import repository as catalog_repo
from app.modules.catalog.constants import DEFAULT_CURRENCY, PricingModel
from app.modules.catalog.models import Service, ServiceAddon, ServicePricing
from app.modules.catalog.schemas import serialize_money


def _quantize(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _billable_minutes(
    *,
    requested: int,
    minimum: int,
    increment: int,
) -> int:
    """Ceil requested duration to billing increments, respecting minimum."""
    if increment < 1:
        raise AppError(
            "Invalid billing increment",
            code="invalid_pricing_config",
            status_code=400,
        )
    base = max(requested, minimum)
    # Integer ceiling avoids float precision issues for large durations.
    steps = -(-base // increment)
    return steps * increment


def resolve_pricing_config(
    db: Session,
    *,
    service: Service,
    variant_id: int | None,
) -> tuple[ServicePricing | None, str | None]:
    """Return (pricing, source) where source is 'variant' or 'service'."""
    if variant_id is not None:
        variant = catalog_repo.get_variant(db, variant_id)
        if variant is None or variant.service_id != service.id:
            raise AppError(
                "Variant does not belong to this service",
                code="invalid_variant",
                status_code=400,
            )
        if not variant.is_active:
            raise AppError(
                "Variant is not available",
                code="variant_inactive",
                status_code=400,
            )
        variant_pricing = catalog_repo.get_active_pricing_for_variant(db, variant_id)
        if variant_pricing is not None:
            return variant_pricing, "variant"
        service_pricing = catalog_repo.get_active_pricing_for_service(db, service.id)
        if service_pricing is not None:
            return service_pricing, "service"
        return None, None
    service_pricing = catalog_repo.get_active_pricing_for_service(db, service.id)
    if service_pricing is not None:
        return service_pricing, "service"
    return None, None


def _load_addons(
    db: Session,
    *,
    service_id: int,
    addon_ids: list[int],
) -> list[ServiceAddon]:
    if not addon_ids:
        return []
    if len(addon_ids) != len(set(addon_ids)):
        raise AppError(
            "Duplicate add-ons are not allowed",
            code="duplicate_addons",
            status_code=400,
        )
    addons: list[ServiceAddon] = []
    for addon_id in addon_ids:
        addon = catalog_repo.get_addon(db, addon_id)
        if addon is None or addon.service_id != service_id:
            raise AppError(
                "Add-on does not belong to this service",
                code="invalid_addon",
                status_code=400,
            )
        if not addon.is_active:
            raise AppError(
                "Add-on is not available",
                code="addon_inactive",
                status_code=400,
            )
        addons.append(addon)
    return addons


def estimate_price(
    db: Session,
    *,
    service_id: int,
    variant_id: int | None = None,
    addon_ids: list[int] | None = None,
    duration_minutes: int | None = None,
    require_public: bool = True,
) -> dict[str, Any]:
    """Calculate a catalogue price estimate. Does not create bookings."""
    service = catalog_repo.get_service(db, service_id)
    if service is None:
        raise AppError("Service not found", code="not_found", status_code=404)

    if require_public:
        sub = service.subcategory
        cat = sub.category if sub else None
        if (
            not service.is_active
            or not service.is_published
            or sub is None
            or not sub.is_active
            or cat is None
            or not cat.is_active
        ):
            raise AppError("Service not found", code="not_found", status_code=404)

    pricing, pricing_source = resolve_pricing_config(
        db, service=service, variant_id=variant_id
    )
    addons = _load_addons(db, service_id=service.id, addon_ids=addon_ids or [])
    addon_subtotal = _quantize(sum((a.price for a in addons), Decimal("0.00")))
    selected_addons = [
        {
            "id": a.id,
            "name": a.name,
            "price": serialize_money(a.price),
        }
        for a in addons
    ]

    if pricing is None:
        return {
            "service_id": service.id,
            "variant_id": variant_id,
            "pricing_model": None,
            "pricing_source": None,
            "currency": DEFAULT_CURRENCY.value,
            "base_price": None,
            "selected_addons": selected_addons,
            "addon_subtotal": serialize_money(addon_subtotal),
            "estimated_subtotal": None,
            "duration": None,
            "inspection_fee": None,
            "inspection_fee_credited": None,
            "inspection_fee_credit_note": None,
            "is_final": False,
            "is_configured": False,
            "explanation": "Pricing is not configured for this selection.",
        }

    try:
        model = PricingModel(pricing.pricing_model)
    except ValueError as exc:
        raise AppError(
            "Invalid pricing configuration",
            code="invalid_pricing_config",
            status_code=400,
        ) from exc
    currency = pricing.currency or DEFAULT_CURRENCY.value
    explanation = pricing.explanation or ""
    source_note = ""
    if variant_id is not None and pricing_source == "service":
        source_note = (
            " Selected variant has no active pricing; service-level pricing applies."
        )

    if model == PricingModel.FIXED:
        if pricing.amount is None:
            raise AppError(
                "FIXED pricing requires amount",
                code="invalid_pricing_config",
                status_code=400,
            )
        base = _quantize(pricing.amount)
        subtotal = _quantize(base + addon_subtotal)
        return {
            "service_id": service.id,
            "variant_id": variant_id,
            "pricing_model": model.value,
            "pricing_source": pricing_source,
            "currency": currency,
            "base_price": serialize_money(base),
            "selected_addons": selected_addons,
            "addon_subtotal": serialize_money(addon_subtotal),
            "estimated_subtotal": serialize_money(subtotal),
            "duration": None,
            "inspection_fee": None,
            "inspection_fee_credited": None,
            "inspection_fee_credit_note": None,
            "is_final": True,
            "is_configured": True,
            "explanation": (
                explanation or "Fixed catalogue price for the selection."
            )
            + source_note,
        }

    if model == PricingModel.STARTING_FROM:
        if pricing.amount is None:
            raise AppError(
                "STARTING_FROM pricing requires amount",
                code="invalid_pricing_config",
                status_code=400,
            )
        base = _quantize(pricing.amount)
        indicative = _quantize(base + addon_subtotal)
        return {
            "service_id": service.id,
            "variant_id": variant_id,
            "pricing_model": model.value,
            "pricing_source": pricing_source,
            "currency": currency,
            "base_price": serialize_money(base),
            "selected_addons": selected_addons,
            "addon_subtotal": serialize_money(addon_subtotal),
            "estimated_subtotal": serialize_money(indicative),
            "duration": None,
            "inspection_fee": None,
            "inspection_fee_credited": None,
            "inspection_fee_credit_note": None,
            "is_final": False,
            "is_configured": True,
            "explanation": (
                explanation
                or "Starting price only. Final amount may change after assessment."
            )
            + source_note,
        }

    if model == PricingModel.HOURLY:
        if (
            pricing.hourly_rate is None
            or pricing.min_duration_minutes is None
            or pricing.billing_increment_minutes is None
        ):
            raise AppError(
                "HOURLY pricing is incomplete",
                code="invalid_pricing_config",
                status_code=400,
            )
        if duration_minutes is None:
            raise AppError(
                "duration_minutes is required for hourly pricing",
                code="duration_required",
                status_code=400,
            )
        billable = _billable_minutes(
            requested=duration_minutes,
            minimum=pricing.min_duration_minutes,
            increment=pricing.billing_increment_minutes,
        )
        # Prefer (rate * minutes) / 60 to reduce intermediate rounding drift.
        base = _quantize(
            (pricing.hourly_rate * Decimal(billable)) / Decimal(60)
        )
        subtotal = _quantize(base + addon_subtotal)
        return {
            "service_id": service.id,
            "variant_id": variant_id,
            "pricing_model": model.value,
            "pricing_source": pricing_source,
            "currency": currency,
            "base_price": serialize_money(base),
            "selected_addons": selected_addons,
            "addon_subtotal": serialize_money(addon_subtotal),
            "estimated_subtotal": serialize_money(subtotal),
            "duration": {
                "requested_minutes": duration_minutes,
                "billable_minutes": billable,
                "min_duration_minutes": pricing.min_duration_minutes,
                "billing_increment_minutes": pricing.billing_increment_minutes,
                "hourly_rate": serialize_money(pricing.hourly_rate),
            },
            "inspection_fee": None,
            "inspection_fee_credited": None,
            "inspection_fee_credit_note": None,
            "is_final": False,
            "is_configured": True,
            "explanation": (
                explanation
                or "Hourly estimate based on billable duration; not a booking quote."
            )
            + source_note,
        }

    # INSPECTION_BASED — fee is for the inspection visit only; never a final job quote.
    # Credit/waiver applies at booking time (Phase 4), not deducted from this estimate.
    fee = (
        _quantize(pricing.inspection_fee)
        if pricing.inspection_fee is not None
        else None
    )
    estimated = None
    if fee is not None:
        estimated = _quantize(fee + addon_subtotal)
    credited = bool(pricing.inspection_fee_credited)
    if credited:
        credit_note = (
            "Inspection fee may be credited toward approved work at booking time; "
            "it is not deducted from this catalogue estimate."
        )
    else:
        credit_note = (
            "Inspection fee is charged separately and is not credited "
            "toward later work."
        )
    default_explanation = (
        "Inspection required before a final service quote can be provided. "
        + credit_note
    )
    return {
        "service_id": service.id,
        "variant_id": variant_id,
        "pricing_model": model.value,
        "pricing_source": pricing_source,
        "currency": currency,
        "base_price": serialize_money(fee),
        "selected_addons": selected_addons,
        "addon_subtotal": serialize_money(addon_subtotal),
        "estimated_subtotal": (
            serialize_money(estimated) if estimated is not None else None
        ),
        "duration": None,
        "inspection_fee": serialize_money(fee),
        "inspection_fee_credited": credited,
        "inspection_fee_credit_note": credit_note,
        "is_final": False,
        "is_configured": True,
        "explanation": (explanation or default_explanation) + source_note,
    }


def pricing_display_for_service(db: Session, service: Service) -> dict[str, Any] | None:
    """Compact public pricing label for listings."""
    pricing = catalog_repo.get_active_pricing_for_service(db, service.id)
    if pricing is None:
        # Prefer first active variant pricing for display if service-level missing.
        for variant in service.variants:
            if not variant.is_active:
                continue
            vp = catalog_repo.get_active_pricing_for_variant(db, variant.id)
            if vp is not None:
                pricing = vp
                break
    if pricing is None:
        return None
    model = PricingModel(pricing.pricing_model)
    if model in {PricingModel.FIXED, PricingModel.STARTING_FROM}:
        return {
            "pricing_model": model.value,
            "amount": serialize_money(pricing.amount),
            "currency": pricing.currency,
            "is_final": model == PricingModel.FIXED,
            "label": (
                f"₹{serialize_money(pricing.amount)}"
                if model == PricingModel.FIXED
                else f"From ₹{serialize_money(pricing.amount)}"
            ),
        }
    if model == PricingModel.HOURLY:
        return {
            "pricing_model": model.value,
            "amount": serialize_money(pricing.hourly_rate),
            "currency": pricing.currency,
            "is_final": False,
            "label": f"₹{serialize_money(pricing.hourly_rate)}/hr",
        }
    fee = serialize_money(pricing.inspection_fee)
    return {
        "pricing_model": model.value,
        "amount": fee,
        "currency": pricing.currency,
        "is_final": False,
        "label": "Inspection required" if fee is None else f"Inspection ₹{fee}",
    }
