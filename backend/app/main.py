"""FastAPI application entrypoint."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api.v1.router import api_router
from app.api.v1.schemas import HealthResponse
from app.core.config import get_settings
from app.core.constants import HEALTH_STATUS_OK
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.integrations.redis_client import close_redis_client

# Import models so Alembic/metadata and mappers are registered.
from app.modules.auth import models as _auth_models  # noqa: F401
from app.modules.auth.otp_provider import get_otp_provider
from app.modules.users import models as _user_models  # noqa: F401

settings = get_settings()
configure_logging(settings.log_level)
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    # Fail fast if OTP provider configuration is unsafe.
    get_otp_provider(settings)
    logger.info(
        "Starting %s (%s) env=%s",
        settings.app_name,
        __version__,
        settings.app_env,
    )
    yield
    close_redis_client()
    logger.info("Shutdown complete")


app = FastAPI(
    title=settings.app_name,
    version=__version__,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)
app.include_router(api_router, prefix=settings.api_prefix)


@app.get("/health", response_model=HealthResponse, tags=["health"])
async def root_health() -> HealthResponse:
    return HealthResponse(
        status=HEALTH_STATUS_OK,
        service="homeassist",
        version=__version__,
    )
