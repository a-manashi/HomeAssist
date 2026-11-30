"""Application-wide constants."""

from typing import Final, Literal

APP_VERSION = "0.1.0"
API_VERSION = "v1"

HealthStatus = Literal["ok", "degraded", "error"]
DependencyStatus = Literal["ok", "error"]

HEALTH_STATUS_OK: Final[Literal["ok"]] = "ok"
HEALTH_STATUS_DEGRADED: Final[Literal["degraded"]] = "degraded"
HEALTH_STATUS_ERROR: Final[Literal["error"]] = "error"
