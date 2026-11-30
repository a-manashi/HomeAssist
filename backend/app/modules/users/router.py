"""User profile and address routes."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.modules.auth.dependencies import get_current_active_user
from app.modules.auth.service import get_me
from app.modules.users.models import User
from app.modules.users.schemas import AddressCreateIn, AddressUpdateIn, UserUpdateIn
from app.modules.users.service import (
    create_address,
    delete_address,
    list_my_addresses,
    update_address,
    update_profile,
)

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me")
def read_me(
    user: Annotated[User, Depends(get_current_active_user)],
) -> dict[str, Any]:
    return get_me(user)


@router.patch("/me")
def patch_me(
    body: UserUpdateIn,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_active_user)],
) -> dict[str, Any]:
    return update_profile(db, user=user, payload=body)


@router.get("/me/addresses")
def read_addresses(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_active_user)],
) -> dict[str, Any]:
    return list_my_addresses(db, user=user)


@router.post("/me/addresses", status_code=201)
def post_address(
    body: AddressCreateIn,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_active_user)],
) -> dict[str, Any]:
    return create_address(db, user=user, payload=body)


@router.patch("/me/addresses/{address_id}")
def patch_address(
    address_id: int,
    body: AddressUpdateIn,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_active_user)],
) -> dict[str, Any]:
    return update_address(db, user=user, address_id=address_id, payload=body)


@router.delete("/me/addresses/{address_id}")
def remove_address(
    address_id: int,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_active_user)],
) -> dict[str, Any]:
    return delete_address(db, user=user, address_id=address_id)
