"""User persistence helpers."""

from __future__ import annotations

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.modules.auth.constants import RoleSlug
from app.modules.users.models import Role, User, UserAddress, UserRole


def get_role_by_slug(db: Session, slug: str) -> Role | None:
    return db.scalar(select(Role).where(Role.slug == slug))


def get_user_by_id(
    db: Session, user_id: int, *, for_update: bool = False
) -> User | None:
    statement = (
        select(User)
        .where(User.id == user_id, User.deleted_at.is_(None))
        .options(selectinload(User.roles).selectinload(UserRole.role))
    )
    if for_update:
        statement = statement.with_for_update().execution_options(
            populate_existing=True
        )
    return db.scalar(statement)


def get_user_by_phone(db: Session, phone_number: str) -> User | None:
    return db.scalar(
        select(User)
        .where(User.phone_number == phone_number, User.deleted_at.is_(None))
        .options(selectinload(User.roles).selectinload(UserRole.role))
    )


def create_user(
    db: Session,
    *,
    phone_number: str,
    status: str = "ACTIVE",
    is_phone_verified: bool = False,
) -> User:
    user = User(
        phone_number=phone_number,
        status=status,
        is_phone_verified=is_phone_verified,
    )
    db.add(user)
    db.flush()
    return user


def ensure_user_role(
    db: Session,
    *,
    user: User,
    role_slug: RoleSlug,
    assigned_by: int | None = None,
) -> None:
    role = get_role_by_slug(db, role_slug.value)
    if role is None:
        raise RuntimeError(f"Missing seeded role: {role_slug}")
    existing = db.scalar(
        select(UserRole).where(
            UserRole.user_id == user.id,
            UserRole.role_id == role.id,
        )
    )
    if existing:
        return
    db.add(
        UserRole(
            user_id=user.id,
            role_id=role.id,
            assigned_by=assigned_by,
        )
    )
    db.flush()


def user_role_slugs(user: User) -> list[str]:
    return [ur.role.slug for ur in user.roles if ur.role is not None]


def list_addresses(db: Session, user_id: int) -> list[UserAddress]:
    return list(
        db.scalars(
            select(UserAddress)
            .where(UserAddress.user_id == user_id)
            .order_by(UserAddress.is_default.desc(), UserAddress.id.desc())
        )
    )


def get_address(db: Session, *, user_id: int, address_id: int) -> UserAddress | None:
    return db.scalar(
        select(UserAddress).where(
            UserAddress.id == address_id,
            UserAddress.user_id == user_id,
        )
    )


def clear_default_addresses(db: Session, user_id: int) -> None:
    for address in list_addresses(db, user_id):
        if address.is_default:
            address.is_default = False


def search_users(
    db: Session,
    *,
    query: str | None,
    status: str | None,
    page: int,
    page_size: int,
) -> tuple[list[User], int]:
    stmt: Select[tuple[User]] = (
        select(User)
        .where(User.deleted_at.is_(None))
        .options(selectinload(User.roles).selectinload(UserRole.role))
    )
    count_stmt = select(func.count()).select_from(User).where(User.deleted_at.is_(None))

    if status:
        stmt = stmt.where(User.status == status)
        count_stmt = count_stmt.where(User.status == status)
    if query:
        like = f"%{query.strip()}%"
        filter_expr = or_(
            User.phone_number.ilike(like),
            User.full_name.ilike(like),
            User.email.ilike(like),
        )
        stmt = stmt.where(filter_expr)
        count_stmt = count_stmt.where(filter_expr)

    total = int(db.scalar(count_stmt) or 0)
    rows = list(
        db.scalars(
            stmt.order_by(User.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    )
    return rows, total
