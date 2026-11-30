"""Redis-backed OTP rate limiting with atomic counter+TTL updates."""

from __future__ import annotations

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError
from app.integrations.redis_client import get_redis_client

# Atomically INCR and ensure TTL exists (avoids orphan counters without expiry).
_INCR_WITH_TTL_LUA = """
local count = redis.call('INCR', KEYS[1])
if count == 1 then
  redis.call('EXPIRE', KEYS[1], ARGV[1])
else
  local ttl = redis.call('TTL', KEYS[1])
  if ttl < 0 then
    redis.call('EXPIRE', KEYS[1], ARGV[1])
  end
end
return count
"""


def _incr_with_ttl(key: str, *, ttl_seconds: int) -> int:
    client = get_redis_client()
    count = client.eval(  # type: ignore[no-untyped-call]
        _INCR_WITH_TTL_LUA,
        1,
        key,
        ttl_seconds,
    )
    return int(count)


def enforce_otp_rate_limits(
    *,
    phone_number: str,
    ip_address: str | None,
    settings: Settings | None = None,
) -> None:
    cfg = settings or get_settings()
    phone_key = f"otp:rl:phone:{phone_number}"
    phone_count = _incr_with_ttl(phone_key, ttl_seconds=3600)
    if phone_count > cfg.otp_rate_limit_phone_per_hour:
        raise AppError(
            "Too many OTP requests. Please try again later.",
            code="rate_limited",
            status_code=429,
        )

    if ip_address:
        ip_key = f"otp:rl:ip:{ip_address}"
        ip_count = _incr_with_ttl(ip_key, ttl_seconds=3600)
        if ip_count > cfg.otp_rate_limit_ip_per_hour:
            raise AppError(
                "Too many OTP requests. Please try again later.",
                code="rate_limited",
                status_code=429,
            )


def enforce_otp_verify_rate_limits(
    *,
    phone_number: str,
    ip_address: str | None,
    settings: Settings | None = None,
) -> None:
    """Separate verification attempt throttling alongside per-code attempt caps."""
    cfg = settings or get_settings()
    phone_key = f"otp:rl:verify:phone:{phone_number}"
    phone_count = _incr_with_ttl(phone_key, ttl_seconds=3600)
    if phone_count > cfg.otp_verify_rate_limit_phone_per_hour:
        raise AppError(
            "Too many OTP verification attempts. Please try again later.",
            code="rate_limited",
            status_code=429,
        )

    if ip_address:
        ip_key = f"otp:rl:verify:ip:{ip_address}"
        ip_count = _incr_with_ttl(ip_key, ttl_seconds=3600)
        if ip_count > cfg.otp_verify_rate_limit_ip_per_hour:
            raise AppError(
                "Too many OTP verification attempts. Please try again later.",
                code="rate_limited",
                status_code=429,
            )
