"""Admin API schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.modules.auth.constants import UserStatus


class UserStatusUpdateIn(BaseModel):
    status: UserStatus
    reason: str | None = Field(default=None, max_length=255)
