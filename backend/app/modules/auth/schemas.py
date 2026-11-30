"""Auth API schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.modules.auth.constants import OtpPurpose


class OtpRequestIn(BaseModel):
    phone_number: str = Field(min_length=8, max_length=20)
    purpose: OtpPurpose


class OtpVerifyIn(BaseModel):
    phone_number: str = Field(min_length=8, max_length=20)
    purpose: OtpPurpose
    otp: str = Field(min_length=4, max_length=10)
