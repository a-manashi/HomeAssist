"""Catalogue ORM models."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class ServiceCategory(Base):
    __tablename__ = "service_categories"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(
        String(140), unique=True, nullable=False, index=True
    )
    short_description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    long_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    icon: Mapped[str | None] = mapped_column(String(64), nullable=True)
    image_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    seo_title: Mapped[str | None] = mapped_column(String(160), nullable=True)
    seo_description: Mapped[str | None] = mapped_column(String(320), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    subcategories: Mapped[list[ServiceSubcategory]] = relationship(
        back_populates="category",
        cascade="all, delete-orphan",
    )


class ServiceSubcategory(Base):
    __tablename__ = "service_subcategories"
    __table_args__ = (
        UniqueConstraint("category_id", "slug", name="uq_subcategory_category_slug"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    category_id: Mapped[int] = mapped_column(
        ForeignKey("service_categories.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    slug: Mapped[str] = mapped_column(String(140), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    icon: Mapped[str | None] = mapped_column(String(64), nullable=True)
    image_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    seo_title: Mapped[str | None] = mapped_column(String(160), nullable=True)
    seo_description: Mapped[str | None] = mapped_column(String(320), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    category: Mapped[ServiceCategory] = relationship(back_populates="subcategories")
    services: Mapped[list[Service]] = relationship(
        back_populates="subcategory",
        cascade="all, delete-orphan",
    )


class Service(Base):
    __tablename__ = "services"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    subcategory_id: Mapped[int] = mapped_column(
        ForeignKey("service_subcategories.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    slug: Mapped[str] = mapped_column(
        String(180), unique=True, nullable=False, index=True
    )
    short_description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    detailed_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    main_image_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    what_is_included: Mapped[str | None] = mapped_column(Text, nullable=True)
    what_is_excluded: Mapped[str | None] = mapped_column(Text, nullable=True)
    preparation_instructions: Mapped[str | None] = mapped_column(Text, nullable=True)
    estimated_duration_value: Mapped[int | None] = mapped_column(Integer, nullable=True)
    estimated_duration_unit: Mapped[str | None] = mapped_column(
        String(16), nullable=True
    )
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    available_everywhere: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )
    seo_title: Mapped[str | None] = mapped_column(String(160), nullable=True)
    seo_description: Mapped[str | None] = mapped_column(String(320), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    subcategory: Mapped[ServiceSubcategory] = relationship(back_populates="services")
    gallery_images: Mapped[list[ServiceGalleryImage]] = relationship(
        back_populates="service",
        cascade="all, delete-orphan",
        order_by="ServiceGalleryImage.display_order",
    )
    variants: Mapped[list[ServiceVariant]] = relationship(
        back_populates="service",
        cascade="all, delete-orphan",
        order_by="ServiceVariant.display_order",
    )
    pricing_configs: Mapped[list[ServicePricing]] = relationship(
        back_populates="service",
        cascade="all, delete-orphan",
        foreign_keys="ServicePricing.service_id",
    )
    addons: Mapped[list[ServiceAddon]] = relationship(
        back_populates="service",
        cascade="all, delete-orphan",
        order_by="ServiceAddon.display_order",
    )
    area_links: Mapped[list[ServiceAreaService]] = relationship(
        back_populates="service",
        cascade="all, delete-orphan",
    )


class ServiceGalleryImage(Base):
    __tablename__ = "service_gallery_images"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    service_id: Mapped[int] = mapped_column(
        ForeignKey("services.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    image_url: Mapped[str] = mapped_column(String(512), nullable=False)
    alt_text: Mapped[str | None] = mapped_column(String(160), nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    service: Mapped[Service] = relationship(back_populates="gallery_images")


class ServiceVariant(Base):
    __tablename__ = "service_variants"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    service_id: Mapped[int] = mapped_column(
        ForeignKey("services.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    estimated_duration_value: Mapped[int | None] = mapped_column(Integer, nullable=True)
    estimated_duration_unit: Mapped[str | None] = mapped_column(
        String(16), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    service: Mapped[Service] = relationship(back_populates="variants")
    pricing_configs: Mapped[list[ServicePricing]] = relationship(
        back_populates="variant",
        cascade="all, delete-orphan",
        foreign_keys="ServicePricing.variant_id",
    )


class ServicePricing(Base):
    __tablename__ = "service_pricing"
    __table_args__ = (
        CheckConstraint(
            "(service_id IS NOT NULL AND variant_id IS NULL) OR "
            "(service_id IS NULL AND variant_id IS NOT NULL)",
            name="ck_service_pricing_target_xor",
        ),
        UniqueConstraint(
            "service_id",
            "activation_slot",
            name="uq_service_pricing_service_active",
        ),
        UniqueConstraint(
            "variant_id",
            "activation_slot",
            name="uq_service_pricing_variant_active",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    service_id: Mapped[int | None] = mapped_column(
        ForeignKey("services.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    variant_id: Mapped[int | None] = mapped_column(
        ForeignKey("service_variants.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    pricing_model: Mapped[str] = mapped_column(String(32), nullable=False)
    amount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    hourly_rate: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    min_duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    billing_increment_minutes: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )
    inspection_fee: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2), nullable=True
    )
    inspection_fee_credited: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    currency: Mapped[str] = mapped_column(String(8), default="INR", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    # 'active' when is_active else NULL — enables UNIQUE active config per target.
    activation_slot: Mapped[str | None] = mapped_column(String(16), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    service: Mapped[Service | None] = relationship(
        back_populates="pricing_configs",
        foreign_keys=[service_id],
    )
    variant: Mapped[ServiceVariant | None] = relationship(
        back_populates="pricing_configs",
        foreign_keys=[variant_id],
    )


class ServiceAddon(Base):
    __tablename__ = "service_addons"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    service_id: Mapped[int] = mapped_column(
        ForeignKey("services.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    service: Mapped[Service] = relationship(back_populates="addons")


class ServiceArea(Base):
    __tablename__ = "service_areas"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    slug: Mapped[str] = mapped_column(
        String(140), unique=True, nullable=False, index=True
    )
    city: Mapped[str] = mapped_column(String(120), nullable=False, default="Kolkata")
    state: Mapped[str] = mapped_column(
        String(120), nullable=False, default="West Bengal"
    )
    country: Mapped[str] = mapped_column(String(120), nullable=False, default="India")
    postal_code: Mapped[str | None] = mapped_column(String(20), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    service_links: Mapped[list[ServiceAreaService]] = relationship(
        back_populates="service_area",
        cascade="all, delete-orphan",
    )


class ServiceAreaService(Base):
    __tablename__ = "service_area_services"
    __table_args__ = (
        UniqueConstraint(
            "service_id",
            "service_area_id",
            name="uq_service_area_service",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    service_id: Mapped[int] = mapped_column(
        ForeignKey("services.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    service_area_id: Mapped[int] = mapped_column(
        ForeignKey("service_areas.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    service: Mapped[Service] = relationship(back_populates="area_links")
    service_area: Mapped[ServiceArea] = relationship(back_populates="service_links")
