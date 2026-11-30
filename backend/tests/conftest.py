"""Shared pytest fixtures."""

from __future__ import annotations

import os
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

# Prefer localhost for host-side tests unless Docker hostnames are intentional.
os.environ.setdefault("MYSQL_HOST", "localhost")
os.environ.setdefault("REDIS_HOST", "localhost")
os.environ.setdefault("CELERY_BROKER_URL", "redis://localhost:6379/1")
os.environ.setdefault("CELERY_RESULT_BACKEND", "redis://localhost:6379/2")
os.environ.setdefault("MYSQL_DATABASE", "homeassist_db")
os.environ.setdefault("MYSQL_USER", "homeassist")
os.environ.setdefault("MYSQL_PASSWORD", "change_me")
os.environ.setdefault("JWT_SECRET_KEY", "development_only_change_me")

from app.core.config import get_settings
from app.main import app

get_settings.cache_clear()


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def settings():
    get_settings.cache_clear()
    return get_settings()
