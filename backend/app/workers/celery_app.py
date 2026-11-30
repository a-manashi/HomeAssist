"""Celery application foundation."""

from __future__ import annotations

from celery import Celery

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "homeassist",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_ignore_result=False,
    broker_connection_retry_on_startup=True,
)


@celery_app.task(name="homeassist.smoke_ping")  # type: ignore[misc]
def smoke_ping() -> dict[str, str]:
    """Harmless infrastructure smoke-test task."""
    return {"status": "ok", "task": "smoke_ping"}
