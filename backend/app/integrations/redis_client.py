"""Redis connection helpers."""

from __future__ import annotations

import redis
from redis import Redis

from app.core.config import get_settings

_redis_client: Redis[str] | None = None


def get_redis_client() -> Redis[str]:
    global _redis_client
    if _redis_client is None:
        settings = get_settings()
        _redis_client = redis.Redis(
            host=settings.redis_host,
            port=settings.redis_port,
            db=settings.redis_db,
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2,
        )
    return _redis_client


def check_redis_connection(client: Redis[str] | None = None) -> bool:
    redis_client = client or get_redis_client()
    return bool(redis_client.ping())


def close_redis_client() -> None:
    global _redis_client
    if _redis_client is not None:
        _redis_client.close()
        _redis_client = None
