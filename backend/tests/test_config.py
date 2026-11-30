"""Configuration validation tests."""

from __future__ import annotations

import pytest
from app.core.config import Settings, build_database_url, get_settings
from pydantic import ValidationError


def test_settings_load_from_environment(settings: Settings) -> None:
    assert settings.app_name == "HomeAssist"
    assert settings.api_prefix == "/api/v1"
    assert settings.mysql_database
    assert settings.mysql_user
    assert settings.mysql_password
    assert settings.mysql_host
    assert settings.mysql_port > 0
    assert settings.database_url == build_database_url(
        user=settings.mysql_user,
        password=settings.mysql_password,
        host=settings.mysql_host,
        port=settings.mysql_port,
        database=settings.mysql_database,
    )
    assert "mysql+pymysql://" in settings.database_url
    assert settings.cors_origin_list


def test_build_database_url_is_shared() -> None:
    url = build_database_url(
        user="homeassist",
        password="p@ss/word",
        host="127.0.0.1",
        port=3307,
        database="homeassist_db",
    )
    assert url.startswith("mysql+pymysql://homeassist:")
    assert "@127.0.0.1:3307/homeassist_db?charset=utf8mb4" in url
    assert "p%40ss%2Fword" in url


def _set_required_env(monkeypatch: pytest.MonkeyPatch) -> None:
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
    monkeypatch.setenv("OTP_PROVIDER", "development")


def test_api_prefix_normalization(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _set_required_env(monkeypatch)
    monkeypatch.setenv("API_PREFIX", "api/v1/")
    get_settings.cache_clear()
    settings = Settings()
    assert settings.api_prefix == "/api/v1"
    get_settings.cache_clear()


def test_blank_password_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    _set_required_env(monkeypatch)
    monkeypatch.setenv("MYSQL_PASSWORD", "")
    get_settings.cache_clear()
    with pytest.raises(ValidationError):
        Settings()
    get_settings.cache_clear()


def test_production_rejects_placeholder_password(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("MYSQL_ROOT_PASSWORD", "change_me_root")
    monkeypatch.setenv("MYSQL_DATABASE", "homeassist_db")
    monkeypatch.setenv("MYSQL_USER", "homeassist")
    monkeypatch.setenv("MYSQL_PASSWORD", "change_me")
    monkeypatch.setenv("MYSQL_HOST", "mysql")
    monkeypatch.setenv("MYSQL_PORT", "3306")
    monkeypatch.setenv("REDIS_HOST", "redis")
    monkeypatch.setenv("CELERY_BROKER_URL", "redis://redis:6379/1")
    monkeypatch.setenv("CELERY_RESULT_BACKEND", "redis://redis:6379/2")
    monkeypatch.setenv("JWT_SECRET_KEY", "change_me")
    monkeypatch.setenv("OTP_HASH_PEPPER", "change_me")
    monkeypatch.setenv("OTP_PROVIDER", "msg91")
    monkeypatch.setenv("MSG91_AUTH_KEY", "change_me")
    monkeypatch.setenv("MSG91_TEMPLATE_ID", "tpl_demo")
    get_settings.cache_clear()
    with pytest.raises(ValueError, match="Insecure placeholder"):
        get_settings()
    get_settings.cache_clear()


def test_production_rejects_development_otp_provider(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("MYSQL_ROOT_PASSWORD", "strong-root-secret")
    monkeypatch.setenv("MYSQL_DATABASE", "homeassist_db")
    monkeypatch.setenv("MYSQL_USER", "homeassist")
    monkeypatch.setenv("MYSQL_PASSWORD", "strong-db-secret")
    monkeypatch.setenv("MYSQL_HOST", "mysql")
    monkeypatch.setenv("MYSQL_PORT", "3306")
    monkeypatch.setenv("REDIS_HOST", "redis")
    monkeypatch.setenv("CELERY_BROKER_URL", "redis://redis:6379/1")
    monkeypatch.setenv("CELERY_RESULT_BACKEND", "redis://redis:6379/2")
    monkeypatch.setenv("JWT_SECRET_KEY", "strong-jwt-secret-key")
    monkeypatch.setenv("OTP_HASH_PEPPER", "strong-otp-pepper")
    monkeypatch.setenv("OTP_PROVIDER", "development")
    get_settings.cache_clear()
    with pytest.raises(ValueError, match="OTP_PROVIDER=development"):
        get_settings()
    get_settings.cache_clear()
