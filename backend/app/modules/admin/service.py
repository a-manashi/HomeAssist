"""Admin user-management service."""

from __future__ import annotations

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import AppError, NotFoundError
from app.core.security import utcnow
from app.modules.auth.constants import RoleSlug, UserStatus
from app.modules.auth.models import LoginHistory
from app.modules.auth.service import (
    get_user_or_404,
    invalidate_user_authorization,
    serialize_user,
)
from app.modules.users import repository as user_repo
from app.modules.users.models import User


def list_users(
    db: Session,
    *,
    query: str | None,
    status: str | None,
    page: int,
    page_size: int,
) -> dict[str, Any]:
    page = max(page, 1)
    page_size = min(max(page_size, 1), 100)
    rows, total = user_repo.search_users(
        db,
        query=query,
        status=status,
        page=page,
        page_size=page_size,
    )
    return {
        "success": True,
        "data": [serialize_user(row) for row in rows],
        "meta": {"page": page, "page_size": page_size, "total": total},
    }


def get_user_detail(db: Session, user_id: int) -> dict[str, Any]:
    user = get_user_or_404(db, user_id)
    return {"success": True, "data": serialize_user(user)}


def update_user_status(
    db: Session,
    *,
    actor: User,
    user_id: int,
    status: UserStatus,
) -> dict[str, Any]:
    target = user_repo.get_user_by_id(db, user_id, for_update=True)
    if target is None:
        raise NotFoundError("User not found")
    actor_roles = set(user_repo.user_role_slugs(actor))
    target_roles = set(user_repo.user_role_slugs(target))

    if RoleSlug.SUPER_ADMIN.value in target_roles and (
        RoleSlug.SUPER_ADMIN.value not in actor_roles
    ):
        raise AppError(
            "Only super admins can modify super admin accounts",
            code="forbidden",
            status_code=403,
        )

    previous = target.status
    target.status = status.value
    if previous != status.value:
        # Role/status changes must invalidate bearer and refresh sessions promptly.
        invalidate_user_authorization(db, target)
        db.add(
            LoginHistory(
                user_id=target.id,
                actor_user_id=actor.id,
                event_type="admin_user_status_changed",
                previous_status=previous,
                new_status=status.value,
                phone_number="",
                success=True,
                created_at=utcnow(),
            )
        )
    db.commit()
    refreshed = get_user_or_404(db, user_id)
    return {"success": True, "data": serialize_user(refreshed)}


def list_login_history(
    db: Session,
    *,
    user_id: int,
    page: int,
    page_size: int,
) -> dict[str, Any]:
    get_user_or_404(db, user_id)
    page = max(page, 1)
    page_size = min(max(page_size, 1), 100)
    total = int(
        db.scalar(
            select(func.count()).select_from(LoginHistory).where(
                LoginHistory.user_id == user_id
            )
        )
        or 0
    )
    rows = list(
        db.scalars(
            select(LoginHistory)
            .where(LoginHistory.user_id == user_id)
            .order_by(LoginHistory.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    )
    data = [
        {
            "id": row.id,
            "event_type": row.event_type,
            "actor_user_id": row.actor_user_id,
            "previous_status": row.previous_status,
            "new_status": row.new_status,
            "success": row.success,
            "failure_reason": row.failure_reason,
            "ip_address": row.ip_address,
            "user_agent": row.user_agent,
            "created_at": row.created_at.isoformat() if row.created_at else None,
        }
        for row in rows
    ]
    return {
        "success": True,
        "data": data,
        "meta": {"page": page, "page_size": page_size, "total": total},
    }
