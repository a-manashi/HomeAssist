"""Pydantic schemas for catalogue APIs."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.modules.catalog.constants import DurationUnit, PricingModel


def _money_str(value: Decimal | None) -> str | None:
    if value is None:
        return None
    return f"{value.quantize(Decimal('0.01'))}"


class MoneyOut(BaseModel):
    """Helper mixin-style validators for decimal string money fields."""

    model_config = ConfigDict(from_attributes=True)


# ---- Category ----


class CategoryCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    slug: str = Field(min_length=1, max_length=140)
    short_description: str | None = Field(default=None, max_length=255)
    long_description: str | None = None
    icon: str | None = Field(default=None, max_length=64)
    image_url: str | None = Field(default=None, max_length=512)
    display_order: int = 0
    is_active: bool = True
    seo_title: str | None = Field(default=None, max_length=160)
    seo_description: str | None = Field(default=None, max_length=320)


class CategoryUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    slug: str | None = Field(default=None, min_length=1, max_length=140)
    short_description: str | None = Field(default=None, max_length=255)
    long_description: str | None = None
    icon: str | None = Field(default=None, max_length=64)
    image_url: str | None = Field(default=None, max_length=512)
    display_order: int | None = None
    is_active: bool | None = None
    seo_title: str | None = Field(default=None, max_length=160)
    seo_description: str | None = Field(default=None, max_length=320)


# ---- Subcategory ----


class SubcategoryCreateIn(BaseModel):
    category_id: int
    name: str = Field(min_length=1, max_length=120)
    slug: str = Field(min_length=1, max_length=140)
    description: str | None = None
    icon: str | None = Field(default=None, max_length=64)
    image_url: str | None = Field(default=None, max_length=512)
    display_order: int = 0
    is_active: bool = True
    seo_title: str | None = Field(default=None, max_length=160)
    seo_description: str | None = Field(default=None, max_length=320)


class SubcategoryUpdateIn(BaseModel):
    category_id: int | None = None
    name: str | None = Field(default=None, min_length=1, max_length=120)
    slug: str | None = Field(default=None, min_length=1, max_length=140)
    description: str | None = None
    icon: str | None = Field(default=None, max_length=64)
    image_url: str | None = Field(default=None, max_length=512)
    display_order: int | None = None
    is_active: bool | None = None
    seo_title: str | None = Field(default=None, max_length=160)
    seo_description: str | None = Field(default=None, max_length=320)


# ---- Service ----


class ServiceCreateIn(BaseModel):
    subcategory_id: int
    name: str = Field(min_length=1, max_length=160)
    slug: str = Field(min_length=1, max_length=180)
    short_description: str | None = Field(default=None, max_length=255)
    detailed_description: str | None = None
    main_image_url: str | None = Field(default=None, max_length=512)
    what_is_included: str | None = None
    what_is_excluded: str | None = None
    preparation_instructions: str | None = None
    estimated_duration_value: int | None = Field(default=None, ge=1)
    estimated_duration_unit: DurationUnit | None = None
    display_order: int = 0
    is_featured: bool = False
    is_active: bool = True
    is_published: bool = False
    available_everywhere: bool = False
    seo_title: str | None = Field(default=None, max_length=160)
    seo_description: str | None = Field(default=None, max_length=320)
    area_ids: list[int] = Field(default_factory=list)
    gallery_urls: list[str] = Field(default_factory=list)


class ServiceUpdateIn(BaseModel):
    subcategory_id: int | None = None
    name: str | None = Field(default=None, min_length=1, max_length=160)
    slug: str | None = Field(default=None, min_length=1, max_length=180)
    short_description: str | None = Field(default=None, max_length=255)
    detailed_description: str | None = None
    main_image_url: str | None = Field(default=None, max_length=512)
    what_is_included: str | None = None
    what_is_excluded: str | None = None
    preparation_instructions: str | None = None
    estimated_duration_value: int | None = Field(default=None, ge=1)
    estimated_duration_unit: DurationUnit | None = None
    display_order: int | None = None
    is_featured: bool | None = None
    is_active: bool | None = None
    is_published: bool | None = None
    available_everywhere: bool | None = None
    seo_title: str | None = Field(default=None, max_length=160)
    seo_description: str | None = Field(default=None, max_length=320)
    area_ids: list[int] | None = None
    gallery_urls: list[str] | None = None


# ---- Variant / Addon / Pricing / Area ----


class VariantCreateIn(BaseModel):
    service_id: int
    name: str = Field(min_length=1, max_length=120)
    description: str | None = None
    display_order: int = 0
    estimated_duration_value: int | None = Field(default=None, ge=1)
    estimated_duration_unit: DurationUnit | None = None
    is_active: bool = True


class VariantUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = None
    display_order: int | None = None
    estimated_duration_value: int | None = Field(default=None, ge=1)
    estimated_duration_unit: DurationUnit | None = None
    is_active: bool | None = None


_MONEY_MAX = Decimal("9999999999.99")


def _bounded_money(value: Decimal | None, *, field: str) -> Decimal | None:
    if value is None:
        return None
    if value < 0:
        raise ValueError(f"{field} must not be negative")
    quantized = value.quantize(Decimal("0.01"))
    if quantized > _MONEY_MAX:
        raise ValueError(f"{field} exceeds maximum allowed amount")
    return quantized


class AddonCreateIn(BaseModel):
    service_id: int
    name: str = Field(min_length=1, max_length=120)
    description: str | None = None
    price: Decimal
    display_order: int = 0
    is_active: bool = True

    @field_validator("price")
    @classmethod
    def non_negative(cls, value: Decimal) -> Decimal:
        bounded = _bounded_money(value, field="price")
        assert bounded is not None
        return bounded


class AddonUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = None
    price: Decimal | None = None
    display_order: int | None = None
    is_active: bool | None = None

    @field_validator("price")
    @classmethod
    def non_negative(cls, value: Decimal | None) -> Decimal | None:
        return _bounded_money(value, field="price")


class PricingCreateIn(BaseModel):
    service_id: int | None = None
    variant_id: int | None = None
    pricing_model: PricingModel
    amount: Decimal | None = None
    hourly_rate: Decimal | None = None
    min_duration_minutes: int | None = Field(default=None, ge=1, le=10080)
    billing_increment_minutes: int | None = Field(default=None, ge=1, le=1440)
    inspection_fee: Decimal | None = None
    inspection_fee_credited: bool = False
    explanation: str | None = None
    is_active: bool = True

    @model_validator(mode="after")
    def validate_target_and_fields(self) -> PricingCreateIn:
        if (self.service_id is None) == (self.variant_id is None):
            raise ValueError("Exactly one of service_id or variant_id is required")
        for field in ("amount", "hourly_rate", "inspection_fee"):
            value = getattr(self, field)
            if value is not None:
                setattr(self, field, _bounded_money(value, field=field))
        if self.pricing_model == PricingModel.FIXED and self.amount is None:
            raise ValueError("FIXED pricing requires amount")
        if self.pricing_model == PricingModel.STARTING_FROM and self.amount is None:
            raise ValueError("STARTING_FROM pricing requires amount")
        if self.pricing_model == PricingModel.HOURLY:
            if self.hourly_rate is None:
                raise ValueError("HOURLY pricing requires hourly_rate")
            if self.min_duration_minutes is None:
                raise ValueError("HOURLY pricing requires min_duration_minutes")
            if self.billing_increment_minutes is None:
                raise ValueError("HOURLY pricing requires billing_increment_minutes")
        return self


class PricingUpdateIn(BaseModel):
    pricing_model: PricingModel | None = None
    amount: Decimal | None = None
    hourly_rate: Decimal | None = None
    min_duration_minutes: int | None = Field(default=None, ge=1, le=10080)
    billing_increment_minutes: int | None = Field(default=None, ge=1, le=1440)
    inspection_fee: Decimal | None = None
    inspection_fee_credited: bool | None = None
    explanation: str | None = None
    is_active: bool | None = None

    @field_validator("amount", "hourly_rate", "inspection_fee")
    @classmethod
    def bounded_money(cls, value: Decimal | None) -> Decimal | None:
        return _bounded_money(value, field="amount")

    @model_validator(mode="after")
    def validate_partial_model_fields(self) -> PricingUpdateIn:
        """Reject incomplete HOURLY field sets when model is being changed."""
        if self.pricing_model == PricingModel.FIXED and self.amount is None:
            # Amount may already exist; service-layer merge validates final state.
            pass
        if self.pricing_model == PricingModel.HOURLY:
            # Service-layer merge validates final row; reject bare model flips.
            if (
                self.hourly_rate is None
                and self.min_duration_minutes is None
                and self.billing_increment_minutes is None
            ):
                raise ValueError(
                    "HOURLY pricing update must include hourly_rate and "
                    "duration fields when changing the pricing model"
                )
        return self


class AreaCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    slug: str = Field(min_length=1, max_length=140)
    city: str = Field(default="Kolkata", max_length=120)
    state: str = Field(default="West Bengal", max_length=120)
    country: str = Field(default="India", max_length=120)
    postal_code: str | None = Field(default=None, max_length=20)
    is_active: bool = True


class AreaUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    slug: str | None = Field(default=None, min_length=1, max_length=140)
    city: str | None = Field(default=None, max_length=120)
    state: str | None = Field(default=None, max_length=120)
    country: str | None = Field(default=None, max_length=120)
    postal_code: str | None = Field(default=None, max_length=20)
    is_active: bool | None = None


class ServiceAreaLinkIn(BaseModel):
    area_ids: list[int]


class PricingEstimateIn(BaseModel):
    service_id: int
    variant_id: int | None = None
    addon_ids: list[int] = Field(default_factory=list)
    duration_minutes: int | None = Field(default=None, ge=1, le=10080)

    @field_validator("addon_ids")
    @classmethod
    def unique_addons(cls, value: list[int]) -> list[int]:
        if len(value) != len(set(value)):
            raise ValueError("duplicate add-on IDs are not allowed")
        return value


def serialize_money(value: Decimal | None) -> str | None:
    return _money_str(value)


def envelope(data: Any, *, meta: dict[str, Any] | None = None) -> dict[str, Any]:
    payload: dict[str, Any] = {"success": True, "data": data}
    if meta is not None:
        payload["meta"] = meta
    return payload
