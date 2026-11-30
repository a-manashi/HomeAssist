"""Admin HTTP routes."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.modules.admin.schemas import UserStatusUpdateIn
from app.modules.admin.service import (
    get_user_detail,
    list_login_history,
    list_users,
    update_user_status,
)
from app.modules.auth.constants import RoleSlug
from app.modules.auth.dependencies import require_privileged_roles
from app.modules.users.models import User

router = APIRouter(prefix="/admin", tags=["admin"])

AdminUser = Annotated[
    User,
    Depends(require_privileged_roles(RoleSlug.ADMIN, RoleSlug.SUPER_ADMIN)),
]


@router.get("/users")
def admin_list_users(
    db: Annotated[Session, Depends(get_db)],
    _: AdminUser,
    q: str | None = Query(default=None),
    status: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> dict[str, Any]:
    return list_users(db, query=q, status=status, page=page, page_size=page_size)


@router.get("/users/{user_id}")
def admin_get_user(
    user_id: int,
    db: Annotated[Session, Depends(get_db)],
    _: AdminUser,
) -> dict[str, Any]:
    return get_user_detail(db, user_id)


@router.patch("/users/{user_id}/status")
def admin_patch_status(
    user_id: int,
    body: UserStatusUpdateIn,
    db: Annotated[Session, Depends(get_db)],
    actor: AdminUser,
) -> dict[str, Any]:
    return update_user_status(db, actor=actor, user_id=user_id, status=body.status)


@router.get("/users/{user_id}/login-history")
def admin_login_history(
    user_id: int,
    db: Annotated[Session, Depends(get_db)],
    _: AdminUser,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> dict[str, Any]:
    return list_login_history(db, user_id=user_id, page=page, page_size=page_size)
