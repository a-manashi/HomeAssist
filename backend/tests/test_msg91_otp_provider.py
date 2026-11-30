"""MSG91 OTP provider unit tests (mocked HTTP; no live SMS)."""

from __future__ import annotations

import logging

import httpx
import pytest
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.modules.auth.otp_provider import (
    MSG91_SEND_OTP_URL,
    MSG91OTPProvider,
    get_otp_provider,
)


def _base_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MYSQL_ROOT_PASSWORD", "root-secret")
    monkeypatch.setenv("MYSQL_DATABASE", "homeassist_db")
    monkeypatch.setenv("MYSQL_USER", "homeassist")
    monkeypatch.setenv("MYSQL_PASSWORD", "db-secret")
    monkeypatch.setenv("MYSQL_HOST", "127.0.0.1")
    monkeypatch.setenv("MYSQL_PORT", "3307")
    monkeypatch.setenv("REDIS_HOST", "127.0.0.1")
    monkeypatch.setenv("CELERY_BROKER_URL", "redis://127.0.0.1:6379/1")
    monkeypatch.setenv("CELERY_RESULT_BACKEND", "redis://127.0.0.1:6379/2")
    monkeypatch.setenv("JWT_SECRET_KEY", "unit-test-jwt-secret-key")
    monkeypatch.setenv("OTP_HASH_PEPPER", "unit-test-otp-pepper")


def test_production_rejects_development_provider(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _base_env(monkeypatch)
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("OTP_PROVIDER", "development")
    monkeypatch.setenv("MSG91_AUTH_KEY", "real-looking-msg91-key")
    monkeypatch.setenv("MSG91_TEMPLATE_ID", "template123")
    get_settings.cache_clear()
    with pytest.raises(ValueError, match="OTP_PROVIDER=development"):
        get_settings()
    get_settings.cache_clear()


def test_msg91_requires_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    _base_env(monkeypatch)
    monkeypatch.setenv("OTP_PROVIDER", "msg91")
    monkeypatch.setenv("MSG91_AUTH_KEY", "")
    monkeypatch.setenv("MSG91_TEMPLATE_ID", "")
    get_settings.cache_clear()
    with pytest.raises(ValueError, match="MSG91_AUTH_KEY"):
        get_settings()
    get_settings.cache_clear()


def test_msg91_success_response(monkeypatch: pytest.MonkeyPatch) -> None:
    _base_env(monkeypatch)
    monkeypatch.setenv("OTP_PROVIDER", "msg91")
    monkeypatch.setenv("MSG91_AUTH_KEY", "test-auth-key")
    monkeypatch.setenv("MSG91_TEMPLATE_ID", "tpl_otp_01")
    get_settings.cache_clear()
    settings = get_settings()

    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url).startswith(MSG91_SEND_OTP_URL)
        assert request.headers.get("authkey") == "test-auth-key"
        assert "otp=" in str(request.url)
        # Ensure OTP is not accidentally placed in logged URL path alone incorrectly
        return httpx.Response(200, json={"type": "success", "request_id": "abc123"})

    transport = httpx.MockTransport(handler)
    client = httpx.Client(transport=transport)
    provider = MSG91OTPProvider(settings, client=client)
    provider.send_otp(phone_number="+919876543210", code="654321", purpose="customer_login")
    get_settings.cache_clear()


def test_msg91_http200_error_payload_is_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _base_env(monkeypatch)
    monkeypatch.setenv("OTP_PROVIDER", "msg91")
    monkeypatch.setenv("MSG91_AUTH_KEY", "test-auth-key")
    monkeypatch.setenv("MSG91_TEMPLATE_ID", "tpl_otp_01")
    get_settings.cache_clear()
    settings = get_settings()

    transport = httpx.MockTransport(
        lambda request: httpx.Response(
            200,
            json={"type": "error", "message": "Invalid authkey", "code": "201"},
        )
    )
    provider = MSG91OTPProvider(settings, client=httpx.Client(transport=transport))
    with pytest.raises(AppError) as exc:
        provider.send_otp(
            phone_number="+919876543210",
            code="111111",
            purpose="customer_login",
        )
    assert exc.value.status_code == 503
    assert "Invalid authkey" not in exc.value.message
    get_settings.cache_clear()


def test_msg91_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    _base_env(monkeypatch)
    monkeypatch.setenv("OTP_PROVIDER", "msg91")
    monkeypatch.setenv("MSG91_AUTH_KEY", "test-auth-key")
    monkeypatch.setenv("MSG91_TEMPLATE_ID", "tpl_otp_01")
    get_settings.cache_clear()
    settings = get_settings()

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.TimeoutException("timeout", request=request)

    provider = MSG91OTPProvider(
        settings,
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    with pytest.raises(AppError) as exc:
        provider.send_otp(
            phone_number="+919876543210",
            code="111111",
            purpose="customer_login",
        )
    assert exc.value.code == "otp_delivery_timeout"
    get_settings.cache_clear()


def test_msg91_rate_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    _base_env(monkeypatch)
    monkeypatch.setenv("OTP_PROVIDER", "msg91")
    monkeypatch.setenv("MSG91_AUTH_KEY", "test-auth-key")
    monkeypatch.setenv("MSG91_TEMPLATE_ID", "tpl_otp_01")
    get_settings.cache_clear()
    settings = get_settings()
    provider = MSG91OTPProvider(
        settings,
        client=httpx.Client(
            transport=httpx.MockTransport(
                lambda r: httpx.Response(429, json={"type": "error", "message": "limit"})
            )
        ),
    )
    with pytest.raises(AppError) as exc:
        provider.send_otp(
            phone_number="+919876543210",
            code="111111",
            purpose="customer_login",
        )
    assert exc.value.status_code == 429
    get_settings.cache_clear()


def test_msg91_malformed_response(monkeypatch: pytest.MonkeyPatch) -> None:
    _base_env(monkeypatch)
    monkeypatch.setenv("OTP_PROVIDER", "msg91")
    monkeypatch.setenv("MSG91_AUTH_KEY", "test-auth-key")
    monkeypatch.setenv("MSG91_TEMPLATE_ID", "tpl_otp_01")
    get_settings.cache_clear()
    settings = get_settings()
    provider = MSG91OTPProvider(
        settings,
        client=httpx.Client(
            transport=httpx.MockTransport(lambda r: httpx.Response(200, text="not-json"))
        ),
    )
    with pytest.raises(AppError) as exc:
        provider.send_otp(
            phone_number="+919876543210",
            code="111111",
            purpose="customer_login",
        )
    assert exc.value.code == "otp_delivery_failed"
    get_settings.cache_clear()


def test_credentials_never_logged(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    _base_env(monkeypatch)
    monkeypatch.setenv("OTP_PROVIDER", "msg91")
    monkeypatch.setenv("MSG91_AUTH_KEY", "super-secret-auth-key")
    monkeypatch.setenv("MSG91_TEMPLATE_ID", "tpl_otp_01")
    get_settings.cache_clear()
    settings = get_settings()
    provider = MSG91OTPProvider(
        settings,
        client=httpx.Client(
            transport=httpx.MockTransport(
                lambda r: httpx.Response(
                    200, json={"type": "success", "request_id": "rid"}
                )
            )
        ),
    )
    with caplog.at_level(logging.INFO):
        provider.send_otp(
            phone_number="+919876543210",
            code="999888",
            purpose="customer_login",
        )
    app_logs = " ".join(
        record.getMessage()
        for record in caplog.records
        if record.name.startswith("app.")
    )
    assert "super-secret-auth-key" not in app_logs
    assert "999888" not in app_logs
    get_settings.cache_clear()


def test_factory_returns_msg91(monkeypatch: pytest.MonkeyPatch) -> None:
    _base_env(monkeypatch)
    monkeypatch.setenv("OTP_PROVIDER", "msg91")
    monkeypatch.setenv("MSG91_AUTH_KEY", "test-auth-key")
    monkeypatch.setenv("MSG91_TEMPLATE_ID", "tpl_otp_01")
    get_settings.cache_clear()
    provider = get_otp_provider(get_settings())
    assert isinstance(provider, MSG91OTPProvider)
    get_settings.cache_clear()
