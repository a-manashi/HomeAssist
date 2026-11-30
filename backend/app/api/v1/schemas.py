"""Shared API v1 response schemas."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded", "error"]
    service: str
    version: str | None = None


class ReadyDependency(BaseModel):
    name: str
    status: Literal["ok", "error"]
    detail: str | None = None


class ReadyResponse(BaseModel):
    status: Literal["ok", "degraded", "error"]
    version: str
    checks: list[ReadyDependency] = Field(default_factory=list)


class SuccessResponse(BaseModel):
    success: bool = True
    data: dict[str, Any] | list[Any] | None = None
