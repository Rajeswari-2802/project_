"""
Register ESP32 sensor nodes and manage their keys.

The plain device key is shown ONCE, in the response to "create" or
"rotate key". Copy it into the firmware config (or the simulator key file)
straight away; the backend only keeps its hash and cannot show it again.
"""

from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database.connection import get_db
from models.device import Device
from models.user import COMPANY_ADMIN, SUPER_ADMIN, User
from security.dependencies import (
    can_access_machine, ensure_machine_access, get_current_user, require_roles, scope_by_machine,
)
from security.device_keys import hash_device_key, new_device_key


router = APIRouter(prefix="/api/devices", tags=["Devices"])

admin_only = require_roles(SUPER_ADMIN, COMPANY_ADMIN)


class DeviceCreate(BaseModel):
    device_id: str = Field(..., min_length=3, max_length=64, pattern=r"^[A-Za-z0-9_\-]+$")
    machine_id: str = Field(..., min_length=1, max_length=50)


class DeviceResponse(BaseModel):
    device_id: str
    machine_id: str
    active: bool
    firmware_version: Optional[str] = None
    last_seen_at: Optional[datetime] = None
    last_seq: Optional[int] = None

    class Config:
        from_attributes = True


class DeviceWithKey(DeviceResponse):
    device_key: str = Field(..., description="Shown only once. Store it in the firmware config.")


def _get_device(device_id: str, user: User, db: Session) -> Device:
    d = db.query(Device).filter_by(device_id=device_id).first()
    if d is None or not can_access_machine(d.machine_id, user, db):
        raise HTTPException(404, f"Device '{device_id}' not found.")
    return d


@router.post("", response_model=DeviceWithKey, status_code=201)
def register_device(payload: DeviceCreate, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    ensure_machine_access(payload.machine_id, user, db)
    if db.query(Device).filter_by(device_id=payload.device_id).first():
        raise HTTPException(409, f"Device '{payload.device_id}' already exists.")

    key = new_device_key()
    d = Device(device_id=payload.device_id, machine_id=payload.machine_id, key_hash=hash_device_key(key))
    db.add(d)
    db.commit()
    db.refresh(d)
    return {**DeviceResponse.model_validate(d).model_dump(), "device_key": key}


@router.get("", response_model=List[DeviceResponse])
def list_devices(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = scope_by_machine(db.query(Device), Device.machine_id, user, db)
    return q.order_by(Device.device_id).all()


@router.post("/{device_id}/rotate-key", response_model=DeviceWithKey)
def rotate_key(device_id: str, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    """Issue a new key (e.g. if the old one leaked). The old key stops working immediately."""
    d = _get_device(device_id, user, db)
    key = new_device_key()
    d.key_hash = hash_device_key(key)
    db.commit()
    db.refresh(d)
    return {**DeviceResponse.model_validate(d).model_dump(), "device_key": key}


@router.patch("/{device_id}", response_model=DeviceResponse)
def set_active(device_id: str, active: bool, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    d = _get_device(device_id, user, db)
    d.active = active
    db.commit()
    db.refresh(d)
    return d
