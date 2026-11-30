"""Configuration validation tests."""

from __future__ import annotations

import pytest
from app.core.config import Settings, get_settings
from pydantic import ValidationError


def test_settings_load_defaults(settings: Settings) -> None:
    assert settings.app_name == "HomeAssist"
    assert settings.api_prefix == "/api/v1"
    assert settings.mysql_database == "homeassist_db"
    assert "mysql+pymysql://" in settings.database_url
    assert settings.cors_origin_list


def test_api_prefix_normalization() -> None:
    settings = Settings(API_PREFIX="api/v1/")
    assert settings.api_prefix == "/api/v1"


def test_validate_required_rejects_blank_values(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MYSQL_PASSWORD", "")
    get_settings.cache_clear()
    with pytest.raises((ValueError, ValidationError)):
        Settings().validate_required()
    get_settings.cache_clear()
