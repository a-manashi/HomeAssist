"""Authentication application service."""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError, NotFoundError
from app.core.phone import normalize_phone_number
from app.core.security import (
    as_utc,
    create_access_token,
    generate_otp_code,
    generate_refresh_token,
    hash_otp,
    hash_token,
    new_session_id,
    new_token_family_id,
    utcnow,
)
from app.core.security import verify_otp as verify_otp_code
from app.modules.auth import repository as auth_repo
from app.modules.auth.constants import (
    INACTIVE_STATUSES,
    PURPOSE_REQUIRED_ROLES,
    LoginEventType,
    OtpPurpose,
    RoleSlug,
    UserStatus,
)
from app.modules.auth.otp_provider import get_otp_provider
from app.modules.auth.rate_limit import (
    enforce_otp_rate_limits,
    enforce_otp_verify_rate_limits,
)
from app.modules.users import repository as user_repo
from app.modules.users.models import User


def _generic_auth_error(message: str = "Authentication failed") -> AppError:
    return AppError(message, code="authentication_failed", status_code=401)


def request_otp(
    db: Session,
    *,
    phone_raw: str,
    purpose: OtpPurpose,
    ip_address: str | None,
    user_agent: str | None,
    settings: Settings | None = None,
) -> dict[str, object]:
    cfg = settings or get_settings()
    phone = normalize_phone_number(phone_raw)
    enforce_otp_rate_limits(phone_number=phone, ip_address=ip_address, settings=cfg)

    latest = auth_repo.latest_active_otp(db, phone_number=phone, purpose=purpose.value)
    if latest is not None:
        elapsed = (utcnow() - as_utc(latest.created_at)).total_seconds()
        if elapsed < cfg.otp_resend_cooldown_seconds:
            raise AppError(
                "Please wait before requesting another OTP",
                code="otp_cooldown",
                status_code=429,
            )

    code = generate_otp_code(cfg.otp_length)
    otp_hash = hash_otp(code, pepper=cfg.otp_hash_pepper)
    auth_repo.invalidate_active_otps(db, phone_number=phone, purpose=purpose.value)
    auth_repo.create_otp(
        db,
        phone_number=phone,
        purpose=purpose.value,
        otp_hash=otp_hash,
        expires_at=utcnow() + timedelta(seconds=cfg.otp_expiry_seconds),
        max_attempts=cfg.otp_max_attempts,
        request_ip=ip_address,
    )
    db.flush()
    try:
        get_otp_provider(cfg).send_otp(
            phone_number=phone,
            code=code,
            purpose=purpose.value,
        )
    except Exception:
        # Do not leave a usable OTP when delivery was not accepted.
        db.rollback()
        raise

    auth_repo.add_login_event(
        db,
        phone_number=phone,
        event_type=LoginEventType.OTP_REQUESTED.value,
        success=True,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.commit()

    payload: dict[str, object] = {
        "success": True,
        "data": {
            "phone_number": phone,
            "purpose": purpose.value,
            "expires_in_seconds": cfg.otp_expiry_seconds,
            "resend_cooldown_seconds": cfg.otp_resend_cooldown_seconds,
        },
    }
    # Never return OTP values outside the development provider.
    if cfg.is_development and cfg.otp_provider.lower() == "development":
        payload["data"]["debug_otp"] = code  # type: ignore[index]
    return payload


def _ensure_purpose_access(user: User | None, purpose: OtpPurpose) -> User:
    required = PURPOSE_REQUIRED_ROLES[purpose]

    if purpose == OtpPurpose.CUSTOMER_LOGIN:
        return user  # type: ignore[return-value]

    if user is None:
        raise _generic_auth_error()

    roles = set(user_repo.user_role_slugs(user))
    if required and roles.isdisjoint({r.value for r in required}):
        raise AppError(
            "Account is not registered for this portal",
            code="role_required",
            status_code=403,
        )
    return user


def verify_otp(
    db: Session,
    *,
    phone_raw: str,
    purpose: OtpPurpose,
    code: str,
    ip_address: str | None,
    user_agent: str | None,
    settings: Settings | None = None,
) -> tuple[dict[str, object], str]:
    cfg = settings or get_settings()
    phone = normalize_phone_number(phone_raw)
    enforce_otp_verify_rate_limits(
        phone_number=phone,
        ip_address=ip_address,
        settings=cfg,
    )

    def fail(reason: str, *, user_id: int | None = None) -> None:
        auth_repo.add_login_event(
            db,
            phone_number=phone,
            event_type=LoginEventType.OTP_FAILED.value,
            success=False,
            failure_reason=reason,
            user_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        db.commit()

    # Lock the active OTP row for the duration of verification.
    otp = auth_repo.latest_active_otp(
        db,
        phone_number=phone,
        purpose=purpose.value,
        for_update=True,
    )

    if otp is None:
        fail("otp_not_found")
        raise _generic_auth_error("Invalid or expired OTP")

    if as_utc(otp.expires_at) <= utcnow():
        auth_repo.consume_otp_row(db, otp)
        fail("otp_expired")
        raise _generic_auth_error("Invalid or expired OTP")

    if not auth_repo.register_otp_attempt(db, otp):
        auth_repo.consume_otp_row(db, otp)
        fail("otp_max_attempts")
        raise _generic_auth_error("Invalid or expired OTP")

    if not verify_otp_code(code, otp.otp_hash, pepper=cfg.otp_hash_pepper):
        db.flush()
        fail("otp_mismatch")
        raise _generic_auth_error("Invalid or expired OTP")

    # Consume before role/status checks so a correct code cannot be reused.
    auth_repo.consume_otp_row(db, otp)

    user = user_repo.get_user_by_phone(db, phone)

    try:
        if purpose == OtpPurpose.CUSTOMER_LOGIN:
            if user is None:
                user = user_repo.create_user(
                    db,
                    phone_number=phone,
                    status=UserStatus.ACTIVE.value,
                    is_phone_verified=True,
                )
                user_repo.ensure_user_role(db, user=user, role_slug=RoleSlug.CUSTOMER)
            else:
                user_repo.ensure_user_role(db, user=user, role_slug=RoleSlug.CUSTOMER)
                user.is_phone_verified = True
                if user.status == UserStatus.PENDING.value:
                    user.status = UserStatus.ACTIVE.value
        else:
            user = _ensure_purpose_access(user, purpose)
            user.is_phone_verified = True
            # Bootstrap PENDING accounts activate only after real OTP verification.
            if user.status == UserStatus.PENDING.value:
                user.status = UserStatus.ACTIVE.value
    except AppError as exc:
        fail(exc.code, user_id=user.id if user is not None else None)
        raise

    user = user_repo.get_user_by_phone(db, phone)
    assert user is not None

    if user.status in {s.value for s in INACTIVE_STATUSES}:
        fail(f"status_{user.status.lower()}", user_id=user.id)
        raise AppError(
            "Account is not active",
            code="account_inactive",
            status_code=403,
        )
    if user.status == UserStatus.PENDING.value:
        fail("status_pending", user_id=user.id)
        raise AppError(
            "Account is not active",
            code="account_inactive",
            status_code=403,
        )

    roles = user_repo.user_role_slugs(user)
    access_token = create_access_token(
        user_id=user.id,
        roles=roles,
        auth_purpose=purpose.value,
        token_version=user.token_version,
        settings=cfg,
    )
    raw_refresh = generate_refresh_token()
    family_id = new_token_family_id()
    session_id = new_session_id()
    auth_repo.create_refresh_token_row(
        db,
        user_id=user.id,
        token_hash=hash_token(raw_refresh),
        token_family_id=family_id,
        session_id=session_id,
        auth_purpose=purpose.value,
        expires_at=utcnow() + timedelta(days=cfg.refresh_token_expire_days),
        user_agent=user_agent,
        ip_address=ip_address,
    )
    user.last_login_at = utcnow()
    auth_repo.add_login_event(
        db,
        phone_number=phone,
        event_type=LoginEventType.OTP_VERIFIED.value,
        success=True,
        user_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.commit()

    payload = {
        "success": True,
        "data": {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in_seconds": cfg.access_token_expire_minutes * 60,
            "user": serialize_user(user),
        },
    }
    return payload, raw_refresh


def _auth_payload(
    user: User,
    access_token: str,
    *,
    settings: Settings,
) -> dict[str, object]:
    return {
        "success": True,
        "data": {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in_seconds": settings.access_token_expire_minutes * 60,
            "user": serialize_user(user),
        },
    }


def refresh_session(
    db: Session,
    *,
    raw_refresh: str | None,
    purpose: OtpPurpose,
    ip_address: str | None,
    user_agent: str | None,
    settings: Settings | None = None,
) -> tuple[dict[str, object], str]:
    """Rotate a refresh token under row locking.

    Concurrent duplicate presentations of an already-rotated parent within the
    conflict window receive HTTP 409 ``refresh_already_processed`` and must not
    mint another access token or recover the successor. Outside that window,
    reuse revokes the entire token family.
    """
    cfg = settings or get_settings()
    if not raw_refresh:
        raise _generic_auth_error()

    token_hash = hash_token(raw_refresh)
    # Serialize concurrent rotations for the same token hash.
    row = auth_repo.get_refresh_by_hash(db, token_hash, for_update=True)
    if row is None or row.auth_purpose != purpose.value:
        raise _generic_auth_error()

    if row.revoked_at is not None:
        # Recent rotation race: conflict only — never re-issue tokens from parent.
        if row.replaced_by_token_id is not None:
            rotated_at = row.last_used_at or row.revoked_at
            age = (utcnow() - as_utc(rotated_at)).total_seconds()
            conflict_window = cfg.refresh_concurrent_conflict_seconds
            if conflict_window > 0 and age <= conflict_window:
                db.commit()
                raise AppError(
                    "Refresh already processed",
                    code="refresh_already_processed",
                    status_code=409,
                )

        auth_repo.revoke_token_family(db, row.token_family_id)
        auth_repo.add_login_event(
            db,
            phone_number="",
            event_type=LoginEventType.REFRESH_REUSE.value,
            success=False,
            user_id=row.user_id,
            failure_reason="refresh_reuse",
            ip_address=ip_address,
            user_agent=user_agent,
        )
        db.commit()
        raise _generic_auth_error()

    if as_utc(row.expires_at) <= utcnow():
        row.revoked_at = utcnow()
        db.commit()
        raise _generic_auth_error()

    user = user_repo.get_user_by_id(db, row.user_id)
    if user is None or user.status in {s.value for s in INACTIVE_STATUSES}:
        auth_repo.revoke_token_family(db, row.token_family_id)
        db.commit()
        raise _generic_auth_error()
    if user.status == UserStatus.PENDING.value:
        auth_repo.revoke_token_family(db, row.token_family_id)
        db.commit()
        raise _generic_auth_error()

    # Claim parent under lock before inserting successor.
    if not auth_repo.claim_refresh_token(db, row):
        # Lost the race after lock wait: another worker claimed this row.
        db.commit()
        raise AppError(
            "Refresh already processed",
            code="refresh_already_processed",
            status_code=409,
        )

    roles = user_repo.user_role_slugs(user)
    access_token = create_access_token(
        user_id=user.id,
        roles=roles,
        auth_purpose=row.auth_purpose,
        token_version=user.token_version,
        settings=cfg,
    )
    new_raw = generate_refresh_token()
    new_row = auth_repo.create_refresh_token_row(
        db,
        user_id=user.id,
        token_hash=hash_token(new_raw),
        token_family_id=row.token_family_id,
        session_id=row.session_id,
        auth_purpose=row.auth_purpose,
        expires_at=utcnow() + timedelta(days=cfg.refresh_token_expire_days),
        user_agent=user_agent,
        ip_address=ip_address,
    )
    row.replaced_by_token_id = new_row.id
    auth_repo.add_login_event(
        db,
        phone_number=user.phone_number,
        event_type=LoginEventType.REFRESH.value,
        success=True,
        user_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.commit()
    return _auth_payload(user, access_token, settings=cfg), new_raw


def logout(
    db: Session,
    *,
    raw_refresh: str | None,
    purpose: OtpPurpose,
    user_id: int | None,
    ip_address: str | None,
    user_agent: str | None,
) -> dict[str, object]:
    """Revoke the session/family for the supplied refresh cookie.

    Idempotent: a already-revoked parent still revokes active successors in the
    same token family. Unrelated users are unaffected because lookup is by hash.
    """
    if raw_refresh:
        token_hash = hash_token(raw_refresh)
        row = auth_repo.get_refresh_by_hash(db, token_hash, for_update=True)
        if row is not None and row.auth_purpose == purpose.value:
            auth_repo.revoke_token_family(db, row.token_family_id)
            auth_repo.add_login_event(
                db,
                phone_number="",
                event_type=LoginEventType.LOGOUT.value,
                success=True,
                user_id=row.user_id,
                ip_address=ip_address,
                user_agent=user_agent,
            )
    elif user_id is not None:
        auth_repo.add_login_event(
            db,
            phone_number="",
            event_type=LoginEventType.LOGOUT.value,
            success=True,
            user_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
        )
    db.commit()
    return {"success": True, "data": {"logged_out": True}}


def logout_all(
    db: Session,
    *,
    user: User,
    ip_address: str | None,
    user_agent: str | None,
) -> dict[str, object]:
    auth_repo.revoke_user_tokens(db, user.id)
    auth_repo.add_login_event(
        db,
        phone_number=user.phone_number,
        event_type=LoginEventType.LOGOUT_ALL.value,
        success=True,
        user_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.commit()
    return {"success": True, "data": {"logged_out_all": True}}


def serialize_user(user: User) -> dict[str, object]:
    return {
        "id": user.id,
        "phone_number": user.phone_number,
        "email": user.email,
        "full_name": user.full_name,
        "profile_image": user.profile_image,
        "is_phone_verified": user.is_phone_verified,
        "status": user.status,
        "roles": user_repo.user_role_slugs(user),
        "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None,
    }


def get_me(user: User) -> dict[str, object]:
    return {"success": True, "data": serialize_user(user)}


def require_active_user(user: User) -> User:
    if user.status in {s.value for s in INACTIVE_STATUSES}:
        raise AppError(
            "Account is not active",
            code="account_inactive",
            status_code=403,
        )
    if user.status == UserStatus.PENDING.value:
        raise AppError(
            "Account is not active",
            code="account_inactive",
            status_code=403,
        )
    return user


def invalidate_user_authorization(db: Session, user: User) -> None:
    """Bump token version and revoke refresh sessions after authz changes."""
    user.token_version = int(user.token_version or 1) + 1
    auth_repo.revoke_user_tokens(db, user.id)


def get_user_or_404(db: Session, user_id: int) -> User:
    user = user_repo.get_user_by_id(db, user_id)
    if user is None:
        raise NotFoundError("User not found")
    return user
