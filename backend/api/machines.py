from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database.connection import get_db
from models.company import Company
from models.machine import Machine
from models.user import COMPANY_ADMIN, SUPER_ADMIN, User
from security.dependencies import ensure_machine_access, get_current_user, require_roles


router = APIRouter(prefix="/api/machines", tags=["Machines"])

admin_only = require_roles(SUPER_ADMIN, COMPANY_ADMIN)


# ---------- Schemas ----------

class MachineCreate(BaseModel):
    machine_id: str = Field(..., min_length=1, max_length=50)
    machine_type: str = Field(..., min_length=1, max_length=100)
    manufacturer: Optional[str] = Field(default=None, max_length=100)
    model: Optional[str] = Field(default=None, max_length=100)
    rated_rpm: Optional[float] = Field(default=None, gt=0)
    motor_rating_kw: Optional[float] = Field(default=None, gt=0)
    location: Optional[str] = Field(default=None, max_length=150)
    # Only used when a SUPER_ADMIN creates a machine. Company admins always
    # create machines in their own company.
    company_id: Optional[int] = None


class MachineUpdate(BaseModel):
    machine_type: Optional[str] = None
    manufacturer: Optional[str] = None
    model: Optional[str] = None
    rated_rpm: Optional[float] = None
    motor_rating_kw: Optional[float] = None
    location: Optional[str] = None
    active: Optional[bool] = None
    company_id: Optional[int] = None  # SUPER_ADMIN only: move machine to another company


class MachineResponse(BaseModel):
    machine_id: str
    company_id: Optional[int] = None
    machine_type: str
    manufacturer: Optional[str] = None
    model: Optional[str] = None
    rated_rpm: Optional[float] = None
    motor_rating_kw: Optional[float] = None
    location: Optional[str] = None
    active: bool = True

    class Config:
        from_attributes = True


def _check_company(company_id: Optional[int], db: Session) -> None:
    if company_id is not None and not db.query(Company).filter_by(id=company_id).first():
        raise HTTPException(400, f"Company {company_id} does not exist.")


# ---------- Endpoints ----------

@router.post("", response_model=MachineResponse, status_code=201)
def create_machine(
    payload: MachineCreate,
    db: Session = Depends(get_db),
    user: User = Depends(admin_only),
):
    if db.query(Machine).filter_by(machine_id=payload.machine_id).first():
        raise HTTPException(409, f"Machine '{payload.machine_id}' already exists.")

    data = payload.model_dump()
    if user.role == SUPER_ADMIN:
        _check_company(data["company_id"], db)
    else:
        data["company_id"] = user.company_id

    m = Machine(**data)
    db.add(m)
    db.commit()
    db.refresh(m)
    return m


@router.get("", response_model=List[MachineResponse])
def list_machines(
    active_only: bool = Query(default=False),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    q = db.query(Machine)
    if user.role != SUPER_ADMIN:
        q = q.filter(Machine.company_id == user.company_id)
    if active_only:
        q = q.filter(Machine.active.is_(True))
    return q.order_by(Machine.machine_id).all()


@router.get("/{machine_id}", response_model=MachineResponse)
def get_machine(machine_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return ensure_machine_access(machine_id, user, db)


@router.put("/{machine_id}", response_model=MachineResponse)
def update_machine(
    machine_id: str,
    payload: MachineUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(admin_only),
):
    m = ensure_machine_access(machine_id, user, db)

    changes = payload.model_dump(exclude_unset=True)
    if "company_id" in changes:
        if user.role != SUPER_ADMIN:
            raise HTTPException(403, "Only a SUPER_ADMIN can move a machine to another company.")
        _check_company(changes["company_id"], db)

    for field, value in changes.items():
        setattr(m, field, value)

    db.commit()
    db.refresh(m)
    return m


@router.delete("/{machine_id}", response_model=MachineResponse)
def deactivate_machine(machine_id: str, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    m = ensure_machine_access(machine_id, user, db)
    m.active = False
    db.commit()
    db.refresh(m)
    return m
