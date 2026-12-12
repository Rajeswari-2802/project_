from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database.connection import get_db
from models.sensor import Sensor
from models.user import COMPANY_ADMIN, OPERATOR, SUPER_ADMIN, TECHNICIAN, User
from security.dependencies import (
    can_access_machine,
    ensure_machine_access,
    get_current_user,
    require_roles,
    scope_by_machine,
)


router = APIRouter(prefix="/api/sensors", tags=["Sensors"])

admin_only = require_roles(SUPER_ADMIN, COMPANY_ADMIN)
calibrators = require_roles(SUPER_ADMIN, COMPANY_ADMIN, TECHNICIAN)


SUPPORTED_SENSOR_TYPES = {"vibration", "acoustic", "temperature", "current"}
CALIBRATION_STATUSES = {"NOT_CALIBRATED", "CALIBRATED", "REQUIRES_CALIBRATION"}


# ---------- Schemas ----------

class SensorCreate(BaseModel):
    sensor_id: str = Field(..., min_length=1, max_length=50)
    machine_id: str = Field(..., min_length=1, max_length=50)
    sensor_type: str = Field(..., min_length=1, max_length=50)
    location: Optional[str] = Field(default=None, max_length=150)
    sampling_rate_hz: Optional[float] = Field(default=None, gt=0)
    calibration_status: str = Field(default="NOT_CALIBRATED", max_length=30)


class SensorUpdate(BaseModel):
    sensor_type: Optional[str] = None
    location: Optional[str] = None
    sampling_rate_hz: Optional[float] = None
    calibration_status: Optional[str] = None
    active: Optional[bool] = None


class SensorResponse(BaseModel):
    sensor_id: str
    machine_id: str
    sensor_type: str
    location: Optional[str] = None
    sampling_rate_hz: Optional[float] = None
    calibration_status: str
    active: bool = True

    class Config:
        from_attributes = True


# ---------- Helpers ----------

def _validate_type(t: str) -> str:
    v = t.strip().lower()
    if v not in SUPPORTED_SENSOR_TYPES:
        raise HTTPException(400, f"Unsupported sensor type '{t}'.")
    return v


def _validate_calibration(c: str) -> str:
    v = c.strip().upper()
    if v not in CALIBRATION_STATUSES:
        raise HTTPException(400, f"Invalid calibration status '{c}'.")
    return v


# ---------- Endpoints ----------

@router.post("", response_model=SensorResponse, status_code=201)
def create_sensor(payload: SensorCreate, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    ensure_machine_access(payload.machine_id, user, db)
    if db.query(Sensor).filter_by(sensor_id=payload.sensor_id).first():
        raise HTTPException(409, f"Sensor '{payload.sensor_id}' already exists.")

    data = payload.model_dump()
    data["sensor_type"] = _validate_type(data["sensor_type"])
    data["calibration_status"] = _validate_calibration(data["calibration_status"])

    s = Sensor(**data)
    db.add(s)
    db.commit()
    db.refresh(s)
    return s


@router.get("", response_model=List[SensorResponse])
def list_sensors(
    machine_id: Optional[str] = Query(default=None),
    sensor_type: Optional[str] = Query(default=None),
    active_only: bool = Query(default=False),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    q = scope_by_machine(db.query(Sensor), Sensor.machine_id, user, db)
    if machine_id:
        q = q.filter(Sensor.machine_id == machine_id)
    if sensor_type:
        q = q.filter(Sensor.sensor_type == _validate_type(sensor_type))
    if active_only:
        q = q.filter(Sensor.active.is_(True))
    return q.order_by(Sensor.sensor_id).all()


@router.get("/machine/{machine_id}", response_model=List[SensorResponse])
def get_machine_sensors(machine_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ensure_machine_access(machine_id, user, db)
    return db.query(Sensor).filter_by(machine_id=machine_id).order_by(Sensor.sensor_id).all()


@router.get("/{sensor_id}", response_model=SensorResponse)
def get_sensor(sensor_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    s = db.query(Sensor).filter_by(sensor_id=sensor_id).first()
    if not s or not can_access_machine(s.machine_id, user, db):
        raise HTTPException(404, f"Sensor '{sensor_id}' not found.")
    return s


@router.put("/{sensor_id}", response_model=SensorResponse)
def update_sensor(sensor_id: str, payload: SensorUpdate, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    s = db.query(Sensor).filter_by(sensor_id=sensor_id).first()
    if not s or not can_access_machine(s.machine_id, user, db):
        raise HTTPException(404, f"Sensor '{sensor_id}' not found.")

    data = payload.model_dump(exclude_unset=True)
    if "sensor_type" in data:
        data["sensor_type"] = _validate_type(data["sensor_type"])
    if "calibration_status" in data:
        data["calibration_status"] = _validate_calibration(data["calibration_status"])

    for field, value in data.items():
        setattr(s, field, value)

    db.commit()
    db.refresh(s)
    return s


@router.patch("/{sensor_id}/calibration", response_model=SensorResponse)
def update_calibration(
    sensor_id: str,
    calibration_status: str = Query(...),
    db: Session = Depends(get_db),
    user: User = Depends(calibrators),
):
    s = db.query(Sensor).filter_by(sensor_id=sensor_id).first()
    if not s or not can_access_machine(s.machine_id, user, db):
        raise HTTPException(404, f"Sensor '{sensor_id}' not found.")

    s.calibration_status = _validate_calibration(calibration_status)
    db.commit()
    db.refresh(s)
    return s


@router.delete("/{sensor_id}", response_model=SensorResponse)
def deactivate_sensor(sensor_id: str, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    s = db.query(Sensor).filter_by(sensor_id=sensor_id).first()
    if not s or not can_access_machine(s.machine_id, user, db):
        raise HTTPException(404, f"Sensor '{sensor_id}' not found.")

    s.active = False
    db.commit()
    db.refresh(s)
    return s