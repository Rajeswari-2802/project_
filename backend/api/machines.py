from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database.connection import get_db
from models.machine import Machine


router = APIRouter(prefix="/api/machines", tags=["Machines"])


# ---------- Schemas ----------

class MachineCreate(BaseModel):
    machine_id: str = Field(..., min_length=1, max_length=50)
    machine_type: str = Field(..., min_length=1, max_length=100)
    manufacturer: Optional[str] = Field(default=None, max_length=100)
    model: Optional[str] = Field(default=None, max_length=100)
    rated_rpm: Optional[float] = Field(default=None, gt=0)
    motor_rating_kw: Optional[float] = Field(default=None, gt=0)
    location: Optional[str] = Field(default=None, max_length=150)


class MachineUpdate(BaseModel):
    machine_type: Optional[str] = None
    manufacturer: Optional[str] = None
    model: Optional[str] = None
    rated_rpm: Optional[float] = None
    motor_rating_kw: Optional[float] = None
    location: Optional[str] = None
    active: Optional[bool] = None


class MachineResponse(BaseModel):
    machine_id: str
    machine_type: str
    manufacturer: Optional[str] = None
    model: Optional[str] = None
    rated_rpm: Optional[float] = None
    motor_rating_kw: Optional[float] = None
    location: Optional[str] = None
    active: bool = True

    class Config:
        from_attributes = True


# ---------- Endpoints ----------

@router.post("", response_model=MachineResponse, status_code=201)
def create_machine(payload: MachineCreate, db: Session = Depends(get_db)):
    if db.query(Machine).filter_by(machine_id=payload.machine_id).first():
        raise HTTPException(409, f"Machine '{payload.machine_id}' already exists.")

    m = Machine(**payload.model_dump())
    db.add(m)
    db.commit()
    db.refresh(m)
    return m


@router.get("", response_model=List[MachineResponse])
def list_machines(
    active_only: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    q = db.query(Machine)
    if active_only:
        q = q.filter(Machine.active.is_(True))
    return q.order_by(Machine.machine_id).all()


@router.get("/{machine_id}", response_model=MachineResponse)
def get_machine(machine_id: str, db: Session = Depends(get_db)):
    m = db.query(Machine).filter_by(machine_id=machine_id).first()
    if not m:
        raise HTTPException(404, f"Machine '{machine_id}' not found.")
    return m


@router.put("/{machine_id}", response_model=MachineResponse)
def update_machine(machine_id: str, payload: MachineUpdate, db: Session = Depends(get_db)):
    m = db.query(Machine).filter_by(machine_id=machine_id).first()
    if not m:
        raise HTTPException(404, f"Machine '{machine_id}' not found.")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(m, field, value)

    db.commit()
    db.refresh(m)
    return m


@router.delete("/{machine_id}", response_model=MachineResponse)
def deactivate_machine(machine_id: str, db: Session = Depends(get_db)):
    m = db.query(Machine).filter_by(machine_id=machine_id).first()
    if not m:
        raise HTTPException(404, f"Machine '{machine_id}' not found.")

    m.active = False
    db.commit()
    db.refresh(m)
    return m