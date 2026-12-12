from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database.connection import get_db
from models.company import Company
from models.user import User
from security.dependencies import get_current_user
from security.passwords import verify_password
from security.tokens import create_access_token
from config.settings import settings


router = APIRouter(prefix="/api/auth", tags=["Auth"])


# ---------- Schemas ----------

class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=1, max_length=255)


class UserInfo(BaseModel):
    id: int
    name: str
    email: str
    role: str
    company_id: Optional[int] = None
    company_name: Optional[str] = None


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    user: UserInfo


def user_info(user: User, db: Session) -> dict:
    company = db.query(Company).filter_by(id=user.company_id).first() if user.company_id else None
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "company_id": user.company_id,
        "company_name": company.name if company else None,
    }


# ---------- Endpoints ----------

@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter_by(email=payload.email.strip().lower()).first()

    # Same message for "no such email" and "wrong password",
    # so nobody can use the login form to find out which emails exist.
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password.")
    if not user.active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This account is disabled.")

    return {
        "access_token": create_access_token(user.id),
        "token_type": "bearer",
        "expires_in_minutes": settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        "user": user_info(user, db),
    }


@router.get("/me", response_model=UserInfo)
def me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return user_info(user, db)
