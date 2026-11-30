"""FastAPI application entrypoint."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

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
from app.modules.catalog import models as _catalog_models  # noqa: F401
from app.modules.catalog.media import ensure_media_dirs
from app.modules.users import models as _user_models  # noqa: F401

settings = get_settings()
configure_logging(settings.log_level)
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    # Fail fast if OTP provider configuration is unsafe.
    get_otp_provider(settings)
    ensure_media_dirs(settings)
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

# Public catalogue media only (`/media/catalog/...`). Do not mount the parent
# media root — that would expose any non-catalogue files under MEDIA_ROOT.
_catalog_media_dir = ensure_media_dirs(settings)
_media_mount = f"{settings.media_url_prefix.rstrip('/') or '/media'}/catalog"
app.mount(
    _media_mount,
    StaticFiles(directory=str(_catalog_media_dir)),
    name="media_catalog",
)


@app.get("/health", response_model=HealthResponse, tags=["health"])
async def root_health() -> HealthResponse:
    return HealthResponse(
        status=HEALTH_STATUS_OK,
        service="homeassist",
        version=__version__,
    )
