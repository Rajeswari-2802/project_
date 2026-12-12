"""
User management.

There is no public "sign up" page: in a factory, an administrator creates
accounts for staff. SUPER_ADMIN can manage everyone; COMPANY_ADMIN can
manage users of their own company only, and can never create a SUPER_ADMIN.
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database.connection import get_db
from models.company import Company
from models.user import COMPANY_ADMIN, ROLES, SUPER_ADMIN, User
from security.dependencies import require_roles
from security.passwords import MIN_PASSWORD_LENGTH, hash_password


router = APIRouter(prefix="/api/users", tags=["Users"])

admin_only = require_roles(SUPER_ADMIN, COMPANY_ADMIN)


class UserCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=MIN_PASSWORD_LENGTH, max_length=255)
    role: str
    company_id: Optional[int] = None  # ignored for COMPANY_ADMIN callers (own company is used)


class UserUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    role: Optional[str] = None
    active: Optional[bool] = None
    password: Optional[str] = Field(default=None, min_length=MIN_PASSWORD_LENGTH, max_length=255)


class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    role: str
    company_id: Optional[int] = None
    active: bool

    class Config:
        from_attributes = True


def _check_role(role: str, caller: User) -> str:
    role = role.strip().upper()
    if role not in ROLES:
        raise HTTPException(400, f"Invalid role '{role}'. Allowed: {', '.join(ROLES)}.")
    if role == SUPER_ADMIN and caller.role != SUPER_ADMIN:
        raise HTTPException(403, "Only a SUPER_ADMIN can create or promote a SUPER_ADMIN.")
    return role


def _get_managed_user(user_id: int, caller: User, db: Session) -> User:
    u = db.query(User).filter_by(id=user_id).first()
    if u is None or (caller.role != SUPER_ADMIN and u.company_id != caller.company_id):
        raise HTTPException(404, "User not found.")
    return u


@router.get("", response_model=List[UserResponse])
def list_users(
    company_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    caller: User = Depends(admin_only),
):
    q = db.query(User)
    if caller.role != SUPER_ADMIN:
        q = q.filter(User.company_id == caller.company_id)
    elif company_id is not None:
        q = q.filter(User.company_id == company_id)
    return q.order_by(User.email).all()


@router.post("", response_model=UserResponse, status_code=201)
def create_user(payload: UserCreate, db: Session = Depends(get_db), caller: User = Depends(admin_only)):
    email = payload.email.strip().lower()
    if "@" not in email:
        raise HTTPException(400, "Invalid email address.")
    if db.query(User).filter_by(email=email).first():
        raise HTTPException(409, f"A user with email '{email}' already exists.")

    role = _check_role(payload.role, caller)

    if caller.role == SUPER_ADMIN:
        company_id = None if role == SUPER_ADMIN else payload.company_id
        if role != SUPER_ADMIN:
            if company_id is None or not db.query(Company).filter_by(id=company_id).first():
                raise HTTPException(400, "A valid company_id is required for this role.")
    else:
        company_id = caller.company_id  # company admins can only add staff to their own company

    u = User(
        name=payload.name.strip(),
        email=email,
        password_hash=hash_password(payload.password),
        role=role,
        company_id=company_id,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


@router.patch("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    caller: User = Depends(admin_only),
):
    u = _get_managed_user(user_id, caller, db)

    if u.id == caller.id and (payload.active is False or payload.role is not None):
        raise HTTPException(400, "You cannot disable your own account or change your own role.")
    if u.role == SUPER_ADMIN and caller.role != SUPER_ADMIN:
        raise HTTPException(403, "Only a SUPER_ADMIN can change a SUPER_ADMIN.")

    if payload.name is not None:
        u.name = payload.name.strip()
    if payload.role is not None:
        u.role = _check_role(payload.role, caller)
    if payload.active is not None:
        u.active = payload.active
    if payload.password is not None:
        u.password_hash = hash_password(payload.password)

    db.commit()
    db.refresh(u)
    return u
