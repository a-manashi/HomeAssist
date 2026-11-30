"""User profile and address service."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.phone import normalize_phone_number
from app.modules.auth.service import serialize_user
from app.modules.users import repository as user_repo
from app.modules.users.models import User, UserAddress
from app.modules.users.schemas import AddressCreateIn, AddressUpdateIn, UserUpdateIn


def serialize_address(address: UserAddress) -> dict[str, Any]:
    return {
        "id": address.id,
        "label": address.label,
        "recipient_name": address.recipient_name,
        "phone_number": address.phone_number,
        "address_line_1": address.address_line_1,
        "address_line_2": address.address_line_2,
        "landmark": address.landmark,
        "locality": address.locality,
        "city": address.city,
        "state": address.state,
        "postal_code": address.postal_code,
        "latitude": (
            float(address.latitude) if address.latitude is not None else None
        ),
        "longitude": (
            float(address.longitude) if address.longitude is not None else None
        ),
        "is_default": address.is_default,
    }


def update_profile(
    db: Session,
    *,
    user: User,
    payload: UserUpdateIn,
) -> dict[str, Any]:
    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(user, key, value)
    db.commit()
    refreshed = user_repo.get_user_by_id(db, user.id)
    assert refreshed is not None
    return {"success": True, "data": serialize_user(refreshed)}


def list_my_addresses(db: Session, *, user: User) -> dict[str, Any]:
    rows = user_repo.list_addresses(db, user.id)
    return {"success": True, "data": [serialize_address(row) for row in rows]}


def create_address(
    db: Session,
    *,
    user: User,
    payload: AddressCreateIn,
) -> dict[str, Any]:
    phone = normalize_phone_number(payload.phone_number)
    if payload.is_default:
        user_repo.clear_default_addresses(db, user.id)
    address = UserAddress(
        user_id=user.id,
        label=payload.label,
        recipient_name=payload.recipient_name,
        phone_number=phone,
        address_line_1=payload.address_line_1,
        address_line_2=payload.address_line_2,
        landmark=payload.landmark,
        locality=payload.locality,
        city=payload.city,
        state=payload.state,
        postal_code=payload.postal_code,
        latitude=payload.latitude,
        longitude=payload.longitude,
        is_default=payload.is_default,
    )
    db.add(address)
    db.commit()
    db.refresh(address)
    return {"success": True, "data": serialize_address(address)}


def update_address(
    db: Session,
    *,
    user: User,
    address_id: int,
    payload: AddressUpdateIn,
) -> dict[str, Any]:
    address = user_repo.get_address(db, user_id=user.id, address_id=address_id)
    if address is None:
        raise NotFoundError("Address not found")
    data = payload.model_dump(exclude_unset=True)
    if "phone_number" in data and data["phone_number"]:
        data["phone_number"] = normalize_phone_number(data["phone_number"])
    if data.get("is_default") is True:
        user_repo.clear_default_addresses(db, user.id)
    for key, value in data.items():
        setattr(address, key, value)
    db.commit()
    db.refresh(address)
    return {"success": True, "data": serialize_address(address)}


def delete_address(db: Session, *, user: User, address_id: int) -> dict[str, Any]:
    address = user_repo.get_address(db, user_id=user.id, address_id=address_id)
    if address is None:
        raise NotFoundError("Address not found")
    db.delete(address)
    db.commit()
    return {"success": True, "data": {"deleted": True}}
