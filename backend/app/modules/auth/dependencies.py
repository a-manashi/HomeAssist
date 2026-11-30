"""FastAPI auth dependencies."""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated
from urllib.parse import urlparse

import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.security import decode_access_token
from app.database.session import get_db
from app.modules.auth.constants import OtpPurpose, RoleSlug
from app.modules.auth.service import require_active_user
from app.modules.users import repository as user_repo
from app.modules.users.models import User

bearer_scheme = HTTPBearer(auto_error=False)

PRIVILEGED_PURPOSES = frozenset({OtpPurpose.ADMIN_LOGIN.value})


def get_client_ip(request: Request) -> str | None:
    """Resolve client IP using a single trusted reverse-proxy hop.

    Only when the immediate TCP peer is listed in ``TRUSTED_PROXY_IPS`` do we
    read the canonical header set by Nginx (default ``X-Real-IP``). Spoofed
    ``X-Forwarded-For`` values from untrusted clients are ignored. Multi-value
    forwarded lists are rejected so a prepended spoof cannot win.
    """
    peer = request.client.host if request.client else None
    settings = get_settings()
    trusted = settings.trusted_proxy_ip_set
    if not peer or peer not in trusted:
        return peer

    header_name = settings.trusted_client_ip_header.strip() or "X-Real-IP"
    canonical = request.headers.get(header_name)
    if canonical:
        value = canonical.strip()
        # Reject lists — Nginx must send a single rewritten client address.
        if value and "," not in value and " " not in value:
            return value

    # Do not fall back to leftmost X-Forwarded-For (spoofable).
    return peer


def get_user_agent(request: Request) -> str | None:
    return request.headers.get("user-agent")


def _origin_from_url(value: str) -> str | None:
    # Reject combined fields and characters a URL parser may normalize away.
    if any(not 0x21 <= ord(char) <= 0x7E or char in ",\\#" for char in value):
        return None
    try:
        parsed = urlparse(value)
        port = parsed.port
    except ValueError:
        return None
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or parsed.username is not None
        or parsed.netloc.endswith(":")
        or port == 0
    ):
        return None
    return f"{parsed.scheme}://{parsed.netloc}"


def validate_cookie_csrf(request: Request) -> OtpPurpose:
    """Resolve a single portal from the request's exact trusted origin."""
    values: dict[bytes, bytes] = {}
    for raw_name, value in request.scope.get("headers", ()):
        name = raw_name.lower()
        if name in {b"origin", b"referer"}:
            if name in values:
                raise AppError(
                    "CSRF validation failed", code="csrf_failed", status_code=403
                )
            values[name] = value

    origin = None
    if b"origin" in values:
        supplied = values[b"origin"].decode("latin-1")
        if _origin_from_url(supplied) == supplied:
            origin = supplied
    elif b"referer" in values:
        origin = _origin_from_url(values[b"referer"].decode("latin-1"))

    settings = get_settings()
    portals = {
        OtpPurpose.CUSTOMER_LOGIN: settings.customer_portal_origin,
        OtpPurpose.PROFESSIONAL_LOGIN: settings.professional_portal_origin,
        OtpPurpose.ADMIN_LOGIN: settings.admin_portal_origin,
    }
    matches = [purpose for purpose, allowed in portals.items() if allowed == origin]
    if len(matches) == 1 and origin in settings.cors_origin_list:
        return matches[0]

    raise AppError("CSRF validation failed", code="csrf_failed", status_code=403)


def get_current_user(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AppError("Not authenticated", code="unauthenticated", status_code=401)
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError, TypeError) as exc:
        raise AppError(
            "Invalid or expired token",
            code="invalid_token",
            status_code=401,
        ) from exc

    user = user_repo.get_user_by_id(db, user_id)
    if user is None:
        raise AppError("Not authenticated", code="unauthenticated", status_code=401)

    token_version = payload.get("tv")
    current_version = int(user.token_version or 1)
    try:
        presented = int(token_version) if token_version is not None else None
    except (TypeError, ValueError):
        presented = None
    if presented is None or presented != current_version:
        raise AppError(
            "Invalid or expired token",
            code="invalid_token",
            status_code=401,
        )

    request.state.user_id = user.id
    request.state.auth_purpose = payload.get("purpose")
    request.state.access_roles = payload.get("roles") or []
    return user


def get_current_active_user(
    user: Annotated[User, Depends(get_current_user)],
) -> User:
    return require_active_user(user)


def require_roles(*roles: RoleSlug) -> Callable[..., User]:
    required = {role.value for role in roles}

    def _dependency(
        user: Annotated[User, Depends(get_current_active_user)],
    ) -> User:
        user_roles = set(user_repo.user_role_slugs(user))
        if user_roles.isdisjoint(required):
            raise AppError("Forbidden", code="forbidden", status_code=403)
        return user

    return _dependency


def require_privileged_roles(*roles: RoleSlug) -> Callable[..., User]:
    """Require DB roles and a privileged auth purpose (admin_login session)."""
    required = {role.value for role in roles}

    def _dependency(
        request: Request,
        user: Annotated[User, Depends(get_current_active_user)],
    ) -> User:
        purpose = getattr(request.state, "auth_purpose", None)
        if purpose not in PRIVILEGED_PURPOSES:
            raise AppError(
                "Privileged session required",
                code="privileged_session_required",
                status_code=403,
            )
        user_roles = set(user_repo.user_role_slugs(user))
        if user_roles.isdisjoint(required):
            raise AppError("Forbidden", code="forbidden", status_code=403)
        return user

    return _dependency
