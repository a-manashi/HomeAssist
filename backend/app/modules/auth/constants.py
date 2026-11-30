"""Auth domain constants."""

from __future__ import annotations

from enum import StrEnum


class RoleSlug(StrEnum):
    CUSTOMER = "CUSTOMER"
    PROFESSIONAL = "PROFESSIONAL"
    ADMIN = "ADMIN"
    SUPER_ADMIN = "SUPER_ADMIN"


class UserStatus(StrEnum):
    ACTIVE = "ACTIVE"
    PENDING = "PENDING"
    SUSPENDED = "SUSPENDED"
    BLOCKED = "BLOCKED"
    DEACTIVATED = "DEACTIVATED"


class OtpPurpose(StrEnum):
    CUSTOMER_LOGIN = "customer_login"
    PROFESSIONAL_LOGIN = "professional_login"
    ADMIN_LOGIN = "admin_login"


class LoginEventType(StrEnum):
    OTP_REQUESTED = "otp_requested"
    OTP_VERIFIED = "otp_verified"
    OTP_FAILED = "otp_failed"
    REFRESH = "refresh"
    REFRESH_REUSE = "refresh_reuse"
    LOGOUT = "logout"
    LOGOUT_ALL = "logout_all"


INACTIVE_STATUSES = {
    UserStatus.SUSPENDED,
    UserStatus.BLOCKED,
    UserStatus.DEACTIVATED,
}

PURPOSE_REQUIRED_ROLES: dict[OtpPurpose, set[RoleSlug] | None] = {
    OtpPurpose.CUSTOMER_LOGIN: None,  # auto-create CUSTOMER
    OtpPurpose.PROFESSIONAL_LOGIN: {RoleSlug.PROFESSIONAL},
    OtpPurpose.ADMIN_LOGIN: {RoleSlug.ADMIN, RoleSlug.SUPER_ADMIN},
}
