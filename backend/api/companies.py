from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database.connection import get_db
from models.company import Company
from models.machine import Machine
from models.user import SUPER_ADMIN, User
from security.dependencies import get_current_user, require_roles


router = APIRouter(prefix="/api/companies", tags=["Companies"])


class CompanyCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    contact_information: Optional[str] = Field(default=None, max_length=255)


class CompanyResponse(BaseModel):
    id: int
    name: str
    contact_information: Optional[str] = None
    active: bool
    machine_count: int = 0


def _to_dict(c: Company, db: Session) -> dict:
    return {
        "id": c.id,
        "name": c.name,
        "contact_information": c.contact_information,
        "active": c.active,
        "machine_count": db.query(Machine).filter_by(company_id=c.id).count(),
    }


@router.post("", response_model=CompanyResponse, status_code=201)
def create_company(
    payload: CompanyCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(SUPER_ADMIN)),
):
    name = payload.name.strip()
    if db.query(Company).filter_by(name=name).first():
        raise HTTPException(409, f"Company '{name}' already exists.")
    c = Company(name=name, contact_information=payload.contact_information)
    db.add(c)
    db.commit()
    db.refresh(c)
    return _to_dict(c, db)


@router.get("", response_model=List[CompanyResponse])
def list_companies(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = db.query(Company)
    if user.role != SUPER_ADMIN:
        q = q.filter(Company.id == user.company_id)
    return [_to_dict(c, db) for c in q.order_by(Company.name).all()]


@router.get("/{company_id}", response_model=CompanyResponse)
def get_company(company_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role != SUPER_ADMIN and company_id != user.company_id:
        raise HTTPException(404, "Company not found.")
    c = db.query(Company).filter_by(id=company_id).first()
    if not c:
        raise HTTPException(404, "Company not found.")
    return _to_dict(c, db)
