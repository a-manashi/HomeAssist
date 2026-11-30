"""Catalogue domain constants."""

from __future__ import annotations

from enum import StrEnum


class PricingModel(StrEnum):
    FIXED = "FIXED"
    STARTING_FROM = "STARTING_FROM"
    HOURLY = "HOURLY"
    INSPECTION_BASED = "INSPECTION_BASED"


class DurationUnit(StrEnum):
    MINUTES = "MINUTES"
    HOURS = "HOURS"


class CurrencyCode(StrEnum):
    INR = "INR"


ACTIVATION_SLOT_ACTIVE = "active"

DEFAULT_CURRENCY = CurrencyCode.INR
