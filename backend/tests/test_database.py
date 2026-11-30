"""Database, Redis, and Celery connectivity / integration tests."""

from __future__ import annotations

from app.database.health import check_database_connection
from app.database.session import SessionLocal, get_engine
from app.integrations.redis_client import (
    check_redis_connection,
    close_redis_client,
    get_redis_client,
)
from app.workers.celery_app import celery_app, smoke_ping
from sqlalchemy import text
from sqlalchemy.orm import Session


def test_celery_app_initializes() -> None:
    """Unit-level: Celery application configuration is valid."""
    assert celery_app.main == "homeassist"
    assert celery_app.conf.task_serializer == "json"
    assert celery_app.conf.enable_utc is True
    assert smoke_ping.name == "homeassist.smoke_ping"


def test_database_connection(require_integration: None) -> None:
    """Integration: MySQL accepts connections using application settings."""
    db: Session = SessionLocal()
    try:
        assert check_database_connection(db) is True
    finally:
        db.close()


def test_redis_connection(require_integration: None) -> None:
    """Integration: Redis accepts connections using application settings."""
    close_redis_client()
    assert check_redis_connection(get_redis_client()) is True


def test_celery_smoke_round_trip(require_integration: None) -> None:
    """Integration: a Celery worker executes smoke_ping and returns a result."""
    async_result = smoke_ping.delay()
    payload = async_result.get(timeout=20)
    assert payload == {"status": "ok", "task": "smoke_ping"}
    assert async_result.successful() is True


def test_mysql_utc_session_on_new_and_pooled_connections(require_integration: None) -> None:
    engine = get_engine()
    engine.dispose()
    connection_ids = []
    for _ in range(2):
        with engine.connect() as connection:
            connection_ids.append(connection.scalar(text("SELECT CONNECTION_ID()")))
            assert connection.scalar(text("SELECT @@session.time_zone")) == "+00:00"
            assert connection.scalar(text("SELECT CURRENT_TIMESTAMP = UTC_TIMESTAMP()")) == 1
    assert connection_ids[0] == connection_ids[1]
