"""Phone number normalization helpers."""

from __future__ import annotations

import phonenumbers
from phonenumbers import NumberParseException

from app.core.config import get_settings
from app.core.exceptions import AppError


def normalize_phone_number(raw: str, *, default_region: str | None = None) -> str:
    region = default_region or get_settings().default_phone_region
    try:
        parsed = phonenumbers.parse(raw, region)
    except NumberParseException as exc:
        raise AppError(
            "Invalid phone number",
            code="invalid_phone",
            status_code=422,
        ) from exc

    if not phonenumbers.is_valid_number(parsed):
        raise AppError(
            "Invalid phone number",
            code="invalid_phone",
            status_code=422,
        )

    return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
