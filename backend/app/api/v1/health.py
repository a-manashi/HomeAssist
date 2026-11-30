"""Health and readiness endpoints for API v1."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.v1.schemas import HealthResponse, ReadyDependency, ReadyResponse
from app.core.constants import APP_VERSION, HEALTH_STATUS_ERROR, HEALTH_STATUS_OK
from app.database.health import check_database_connection
from app.database.session import get_db
from app.integrations.redis_client import check_redis_connection, get_redis_client

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def api_health() -> HealthResponse:
    return HealthResponse(
        status=HEALTH_STATUS_OK,
        service="homeassist-api",
        version=APP_VERSION,
    )


@router.get("/health/ready", response_model=ReadyResponse)
async def api_ready(
    response: Response,
    db: Session = Depends(get_db),
) -> ReadyResponse:
    checks: list[ReadyDependency] = []

    try:
        db_ok = check_database_connection(db)
        checks.append(
            ReadyDependency(
                name="mysql",
                status=HEALTH_STATUS_OK if db_ok else HEALTH_STATUS_ERROR,
                detail=None if db_ok else "Unexpected database probe result",
            )
        )
    except Exception:  # noqa: BLE001 - readiness must not leak internals
        checks.append(
            ReadyDependency(
                name="mysql",
                status=HEALTH_STATUS_ERROR,
                detail="Database connectivity check failed",
            )
        )

    try:
        redis_ok = check_redis_connection(get_redis_client())
        checks.append(
            ReadyDependency(
                name="redis",
                status=HEALTH_STATUS_OK if redis_ok else HEALTH_STATUS_ERROR,
                detail=None if redis_ok else "Unexpected Redis probe result",
            )
        )
    except Exception:  # noqa: BLE001
        checks.append(
            ReadyDependency(
                name="redis",
                status=HEALTH_STATUS_ERROR,
                detail="Redis connectivity check failed",
            )
        )

    all_ok = all(check.status == HEALTH_STATUS_OK for check in checks)
    if not all_ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return ReadyResponse(
        status=HEALTH_STATUS_OK if all_ok else HEALTH_STATUS_ERROR,
        version=APP_VERSION,
        checks=checks,
    )
