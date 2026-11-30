"""Authentication HTTP routes."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.database.session import get_db
from app.modules.auth.cookies import (
    COOKIE_NAMES,
    clear_refresh_cookie,
    read_refresh_cookie,
    set_refresh_cookie,
)
from app.modules.auth.dependencies import (
    get_client_ip,
    get_current_active_user,
    get_user_agent,
    validate_cookie_csrf,
)
from app.modules.auth.schemas import OtpRequestIn, OtpVerifyIn
from app.modules.auth.service import (
    get_me,
    logout,
    logout_all,
    refresh_session,
    request_otp,
    verify_otp,
)
from app.modules.users.models import User

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/otp/request")
def otp_request(
    body: OtpRequestIn,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> Any:
    # Browser requests must match the requested OTP purpose. Originless
    # non-browser clients can still authenticate with the normal OTP and role checks.
    if "origin" in request.headers or "referer" in request.headers:
        if validate_cookie_csrf(request) != body.purpose:
            raise AppError("Portal mismatch", code="portal_mismatch", status_code=403)
    return request_otp(
        db,
        phone_raw=body.phone_number,
        purpose=body.purpose,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )


@router.post("/otp/verify")
def otp_verify(
    body: OtpVerifyIn,
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
) -> Any:
    # Browser requests must match the requested OTP purpose. Originless
    # non-browser clients can still authenticate with the normal OTP and role checks.
    if "origin" in request.headers or "referer" in request.headers:
        if validate_cookie_csrf(request) != body.purpose:
            raise AppError("Portal mismatch", code="portal_mismatch", status_code=403)
    payload, refresh = verify_otp(
        db,
        phone_raw=body.phone_number,
        purpose=body.purpose,
        code=body.otp,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )
    set_refresh_cookie(response, refresh, purpose=body.purpose)
    return payload


@router.post("/refresh")
def auth_refresh(
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, Any]:
    purpose = validate_cookie_csrf(request)
    raw = read_refresh_cookie(request.cookies, purpose=purpose)
    payload, refresh = refresh_session(
        db,
        raw_refresh=raw,
        purpose=purpose,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )
    set_refresh_cookie(response, refresh, purpose=purpose)
    return payload


@router.post("/logout")
def auth_logout(
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, Any]:
    purpose = validate_cookie_csrf(request)
    raw = read_refresh_cookie(request.cookies, purpose=purpose)
    payload = logout(
        db,
        raw_refresh=raw,
        purpose=purpose,
        user_id=None,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )
    clear_refresh_cookie(response, purpose=purpose)
    return payload


@router.post("/logout-all")
def auth_logout_all(
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_active_user)],
) -> dict[str, Any]:
    payload = logout_all(
        db,
        user=user,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )
    for purpose in COOKIE_NAMES:
        clear_refresh_cookie(response, purpose=purpose)
    return payload


@router.get("/me")
def auth_me(
    user: Annotated[User, Depends(get_current_active_user)],
) -> dict[str, Any]:
    return get_me(user)
