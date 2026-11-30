"""OTP delivery provider abstraction and implementations.

MSG91 Send OTP (API v5) — documented interface used by MSG91OTPProvider:

- Method: POST
- URL: https://control.msg91.com/api/v5/otp
- Query parameters (not body): mobile, template_id, otp, otp_length, otp_expiry, …
- Header: authkey (MSG91 authentication key); Content-Type: application/json
- Success body: {"type": "success", "request_id": "…"}
- Error bodies may return HTTP 200 with {"type": "error", …}; treat as failure.

Live SMS delivery requires valid MSG91 credentials and an approved OTP template
containing ##OTP##. Unit tests mock HTTP and do not call MSG91.
"""

from __future__ import annotations

from typing import Protocol

import httpx

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError
from app.core.logging import get_logger

logger = get_logger(__name__)

MSG91_SEND_OTP_URL = "https://control.msg91.com/api/v5/otp"


class OTPProvider(Protocol):
    def send_otp(self, *, phone_number: str, code: str, purpose: str) -> None:
        """Deliver OTP. Raises AppError on failure. Must not log the code."""


class DevelopmentOTPProvider:
    """Local development provider. Never allowed in production."""

    def send_otp(self, *, phone_number: str, code: str, purpose: str) -> None:
        # Intentionally do not log the OTP value.
        logger.info(
            "Development OTP dispatched phone=%s purpose=%s",
            phone_number,
            purpose,
        )


class MSG91OTPProvider:
    """Production SMS OTP delivery via MSG91 Send OTP API v5."""

    def __init__(
        self,
        settings: Settings,
        *,
        client: httpx.Client | None = None,
    ) -> None:
        if not settings.msg91_auth_key or not settings.msg91_auth_key.strip():
            raise AppError(
                "OTP provider is not configured",
                code="otp_provider_misconfigured",
                status_code=503,
            )
        if not settings.msg91_template_id or not settings.msg91_template_id.strip():
            raise AppError(
                "OTP provider is not configured",
                code="otp_provider_misconfigured",
                status_code=503,
            )
        self._settings = settings
        self._client = client
        self._owns_client = client is None

    def _get_client(self) -> httpx.Client:
        if self._client is not None:
            return self._client
        self._client = httpx.Client(timeout=self._settings.msg91_timeout_seconds)
        return self._client

    def close(self) -> None:
        if self._owns_client and self._client is not None:
            self._client.close()
            self._client = None

    @staticmethod
    def _mobile_for_msg91(phone_e164: str) -> str:
        # MSG91 expects international digits with country code, no leading '+'.
        return phone_e164.lstrip("+")

    def send_otp(self, *, phone_number: str, code: str, purpose: str) -> None:
        cfg = self._settings
        otp_expiry_minutes = max(1, (cfg.otp_expiry_seconds + 59) // 60)
        params: dict[str, str | int] = {
            "mobile": self._mobile_for_msg91(phone_number),
            "template_id": cfg.msg91_template_id,
            "otp": code,
            "otp_length": cfg.otp_length,
            "otp_expiry": otp_expiry_minutes,
            "realTimeResponse": 1,
        }
        # Optional sender is template-bound in MSG91 OTP flows; include only if set.
        if cfg.msg91_sender_id:
            params["sender"] = cfg.msg91_sender_id

        headers = {
            "authkey": cfg.msg91_auth_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        # Do not log authkey, OTP, or Authorization-equivalent headers.
        logger.info(
            "MSG91 OTP send requested phone=%s purpose=%s template_configured=%s",
            phone_number,
            purpose,
            bool(cfg.msg91_template_id),
        )

        # OTP is a required MSG91 query parameter per API docs. Avoid enabling
        # verbose httpx request logging in production so OTP values are not logged.
        try:
            response = self._get_client().post(
                MSG91_SEND_OTP_URL,
                params=params,
                headers=headers,
                json={},
            )
        except httpx.TimeoutException as exc:
            logger.warning("MSG91 OTP send timed out purpose=%s", purpose)
            raise AppError(
                "OTP delivery timed out. Please try again.",
                code="otp_delivery_timeout",
                status_code=503,
            ) from exc
        except httpx.HTTPError as exc:
            logger.warning(
                "MSG91 OTP transport error purpose=%s error_type=%s",
                purpose,
                type(exc).__name__,
            )
            raise AppError(
                "OTP delivery failed. Please try again.",
                code="otp_delivery_failed",
                status_code=503,
            ) from exc

        self._interpret_response(response)

    def _interpret_response(self, response: httpx.Response) -> None:
        # Never include provider body in public errors (may contain sensitive hints).
        status = response.status_code
        try:
            payload = response.json()
        except ValueError:
            logger.warning("MSG91 OTP returned non-JSON status=%s", status)
            raise AppError(
                "OTP delivery failed. Please try again.",
                code="otp_delivery_failed",
                status_code=503,
            ) from None

        if not isinstance(payload, dict):
            logger.warning("MSG91 OTP returned malformed JSON status=%s", status)
            raise AppError(
                "OTP delivery failed. Please try again.",
                code="otp_delivery_failed",
                status_code=503,
            )

        result_type = str(payload.get("type", "")).lower()
        # Documented: HTTP 200 with type=error is still a failure.
        if status == 429 or str(payload.get("code")) in {"429"}:
            logger.warning("MSG91 OTP rate limited by provider")
            raise AppError(
                "OTP delivery temporarily unavailable. Please try again later.",
                code="otp_delivery_rate_limited",
                status_code=429,
            )

        if status in {401, 403} or result_type == "error":
            logger.warning(
                "MSG91 OTP rejected status=%s type=%s",
                status,
                result_type or "unknown",
            )
            raise AppError(
                "OTP delivery failed. Please try again.",
                code="otp_delivery_failed",
                status_code=503,
            )

        if status >= 400 or result_type != "success":
            logger.warning(
                "MSG91 OTP unexpected response status=%s type=%s",
                status,
                result_type or "unknown",
            )
            raise AppError(
                "OTP delivery failed. Please try again.",
                code="otp_delivery_failed",
                status_code=503,
            )

        logger.info(
            "MSG91 OTP accepted by provider request_id_present=%s",
            bool(payload.get("request_id")),
        )


class StubOTPProvider:
    """Explicit unavailable stub for non-production plumbing tests only."""

    def send_otp(self, *, phone_number: str, code: str, purpose: str) -> None:
        raise AppError(
            "OTP provider is not configured",
            code="otp_provider_unavailable",
            status_code=503,
        )


def get_otp_provider(
    settings: Settings | None = None,
    *,
    http_client: httpx.Client | None = None,
) -> OTPProvider:
    cfg = settings or get_settings()
    provider = cfg.otp_provider.lower().strip()
    if provider == "development":
        if cfg.is_production:
            raise AppError(
                "Development OTP provider cannot run in production",
                code="invalid_otp_provider",
                status_code=500,
            )
        return DevelopmentOTPProvider()
    if provider in {"msg91", "production"}:
        return MSG91OTPProvider(cfg, client=http_client)
    if provider == "stub":
        if cfg.is_production:
            raise AppError(
                "Stub OTP provider cannot run in production",
                code="invalid_otp_provider",
                status_code=500,
            )
        return StubOTPProvider()
    raise AppError(
        "Unknown OTP provider",
        code="invalid_otp_provider",
        status_code=500,
    )
