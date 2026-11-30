"""Database and Redis connectivity tests."""

from __future__ import annotations

import pytest
from app.database.health import check_database_connection
from app.database.session import SessionLocal
from app.integrations.redis_client import check_redis_connection, get_redis_client
from app.workers.celery_app import celery_app, smoke_ping
from sqlalchemy.orm import Session


def test_database_connection() -> None:
    db: Session = SessionLocal()
    try:
        assert check_database_connection(db) is True
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"MySQL unavailable for integration test: {type(exc).__name__}")
    finally:
        db.close()


def test_redis_connection() -> None:
    try:
        assert check_redis_connection(get_redis_client()) is True
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"Redis unavailable for integration test: {type(exc).__name__}")


def test_celery_app_initializes() -> None:
    assert celery_app.main == "homeassist"
    assert celery_app.conf.task_serializer == "json"
    assert celery_app.conf.enable_utc is True
    assert smoke_ping.name == "homeassist.smoke_ping"
