"""Auth persistence helpers."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.security import utcnow
from app.modules.auth.models import LoginHistory, OtpVerification, RefreshToken


def invalidate_active_otps(
    db: Session,
    *,
    phone_number: str,
    purpose: str,
) -> None:
    now = utcnow()
    db.execute(
        update(OtpVerification)
        .where(
            OtpVerification.phone_number == phone_number,
            OtpVerification.purpose == purpose,
            OtpVerification.consumed_at.is_(None),
        )
        .values(consumed_at=now)
    )


def create_otp(
    db: Session,
    *,
    phone_number: str,
    purpose: str,
    otp_hash: str,
    expires_at: datetime,
    max_attempts: int,
    request_ip: str | None,
) -> OtpVerification:
    row = OtpVerification(
        phone_number=phone_number,
        purpose=purpose,
        otp_hash=otp_hash,
        expires_at=expires_at,
        max_attempts=max_attempts,
        request_ip=request_ip,
    )
    db.add(row)
    db.flush()
    return row


def latest_active_otp(
    db: Session,
    *,
    phone_number: str,
    purpose: str,
    for_update: bool = False,
) -> OtpVerification | None:
    stmt = (
        select(OtpVerification)
        .where(
            OtpVerification.phone_number == phone_number,
            OtpVerification.purpose == purpose,
            OtpVerification.consumed_at.is_(None),
        )
        .order_by(OtpVerification.id.desc())
        .limit(1)
    )
    if for_update:
        stmt = stmt.with_for_update()
    return db.scalar(stmt)


def consume_otp_row(db: Session, otp: OtpVerification) -> None:
    otp.consumed_at = utcnow()
    db.flush()


def register_otp_attempt(db: Session, otp: OtpVerification) -> bool:
    """Atomically increment attempts under row lock. Returns False if capped."""
    if otp.attempts >= otp.max_attempts:
        return False
    otp.attempts += 1
    db.flush()
    return True


def create_refresh_token_row(
    db: Session,
    *,
    user_id: int,
    token_hash: str,
    token_family_id: str,
    session_id: str,
    auth_purpose: str,
    expires_at: datetime,
    user_agent: str | None,
    ip_address: str | None,
) -> RefreshToken:
    row = RefreshToken(
        user_id=user_id,
        token_hash=token_hash,
        token_family_id=token_family_id,
        session_id=session_id,
        auth_purpose=auth_purpose,
        expires_at=expires_at,
        user_agent=user_agent,
        ip_address=ip_address,
    )
    db.add(row)
    db.flush()
    return row


def get_refresh_by_hash(
    db: Session,
    token_hash: str,
    *,
    for_update: bool = False,
) -> RefreshToken | None:
    stmt = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    if for_update:
        stmt = stmt.with_for_update()
    return db.scalar(stmt)


def claim_refresh_token(db: Session, row: RefreshToken) -> bool:
    """Revoke the current refresh row if still active. Caller must hold FOR UPDATE."""
    if row.revoked_at is not None:
        return False
    row.revoked_at = utcnow()
    row.last_used_at = utcnow()
    db.flush()
    return True


def revoke_token_family(db: Session, token_family_id: str) -> None:
    now = utcnow()
    db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.token_family_id == token_family_id,
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )


def revoke_user_tokens(db: Session, user_id: int) -> None:
    now = utcnow()
    db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.user_id == user_id,
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )


def add_login_event(
    db: Session,
    *,
    phone_number: str,
    event_type: str,
    success: bool,
    user_id: int | None = None,
    failure_reason: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> None:
    db.add(
        LoginHistory(
            user_id=user_id,
            phone_number=phone_number,
            event_type=event_type,
            success=success,
            failure_reason=failure_reason,
            ip_address=ip_address,
            user_agent=user_agent,
        )
    )
