"""Refresh-token cookie helpers."""

from __future__ import annotations

from fastapi import Response

from app.core.config import Settings, get_settings
from app.modules.auth.constants import OtpPurpose

COOKIE_NAMES = {
    OtpPurpose.CUSTOMER_LOGIN: "homeassist_customer_refresh",
    OtpPurpose.PROFESSIONAL_LOGIN: "homeassist_professional_refresh",
    OtpPurpose.ADMIN_LOGIN: "homeassist_admin_refresh",
}


def set_refresh_cookie(
    response: Response,
    raw_token: str,
    *,
    purpose: OtpPurpose,
    settings: Settings | None = None,
) -> None:
    cfg = settings or get_settings()
    response.set_cookie(
        key=COOKIE_NAMES[purpose],
        value=raw_token,
        httponly=True,
        secure=cfg.refresh_cookie_secure,
        samesite=cfg.refresh_cookie_samesite,  # type: ignore[arg-type]
        path=cfg.refresh_cookie_path,
        max_age=cfg.refresh_token_expire_days * 24 * 60 * 60,
    )


def clear_refresh_cookie(
    response: Response,
    *,
    purpose: OtpPurpose,
    settings: Settings | None = None,
) -> None:
    cfg = settings or get_settings()
    response.delete_cookie(
        key=COOKIE_NAMES[purpose],
        path=cfg.refresh_cookie_path,
    )


def read_refresh_cookie(
    request_cookies: dict[str, str],
    *,
    purpose: OtpPurpose,
) -> str | None:
    return request_cookies.get(COOKIE_NAMES[purpose])
