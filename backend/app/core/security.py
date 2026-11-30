"""Cryptographic helpers for OTP hashing, JWTs, and refresh tokens."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import jwt

from app.core.config import Settings, get_settings


def utcnow() -> datetime:
    return datetime.now(UTC)


def as_utc(value: datetime) -> datetime:
    """Normalize DB/client datetimes to aware UTC (MySQL often returns naive)."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def generate_otp_code(length: int) -> str:
    upper = 10**length
    return f"{secrets.randbelow(upper):0{length}d}"


def hash_otp(code: str, *, pepper: str) -> str:
    digest = hmac.new(
        pepper.encode("utf-8"),
        code.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return digest


def verify_otp(code: str, otp_hash: str, *, pepper: str) -> bool:
    candidate = hash_otp(code, pepper=pepper)
    return hmac.compare_digest(candidate, otp_hash)


def generate_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def new_token_family_id() -> str:
    return uuid4().hex


def new_session_id() -> str:
    return uuid4().hex


def create_access_token(
    *,
    user_id: int,
    roles: list[str],
    auth_purpose: str,
    token_version: int = 1,
    settings: Settings | None = None,
) -> str:
    cfg = settings or get_settings()
    now = utcnow()
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "type": "access",
        "roles": roles,
        "purpose": auth_purpose,
        "tv": int(token_version),
        "iat": int(now.timestamp()),
        "exp": int(
            (now + timedelta(minutes=cfg.access_token_expire_minutes)).timestamp()
        ),
    }
    encoded = jwt.encode(payload, cfg.jwt_secret_key, algorithm=cfg.jwt_algorithm)
    return str(encoded)


def decode_access_token(
    token: str,
    *,
    settings: Settings | None = None,
) -> dict[str, Any]:
    cfg = settings or get_settings()
    payload = jwt.decode(
        token,
        cfg.jwt_secret_key,
        algorithms=[cfg.jwt_algorithm],
    )
    if not isinstance(payload, dict):
        raise jwt.InvalidTokenError("Invalid token payload")
    if payload.get("type") != "access":
        raise jwt.InvalidTokenError("Invalid token type")
    if "sub" not in payload:
        raise jwt.InvalidTokenError("Missing subject")
    return dict(payload)
