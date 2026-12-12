"""
Who is calling, and what may they see?

Every protected endpoint uses these FastAPI dependencies:

    user = Depends(get_current_user)              # must be logged in
    user = Depends(require_roles(COMPANY_ADMIN))  # must also have one of these roles

Company isolation is enforced HERE, on the backend, not by hiding buttons:
- SUPER_ADMIN sees every machine.
- Everyone else sees only machines whose company_id equals their own.
- Asking for another company's machine returns 404 "not found", so a user
  cannot even discover that the machine exists.
"""

from typing import List, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from database.connection import get_db
from models.machine import Machine
from models.user import SUPER_ADMIN, User
from security.tokens import decode_access_token

_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Not logged in or session expired.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorized

    user_id = decode_access_token(credentials.credentials)
    if user_id is None:
        raise unauthorized

    user = db.query(User).filter_by(id=user_id).first()
    if user is None or not user.active:
        raise unauthorized
    return user


def require_roles(*roles: str):
    """Dependency factory: allow only users whose role is in `roles`."""

    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Your role is not allowed to do this.")
        return user

    return checker


# ---------------- Company scoping helpers ----------------

def allowed_machine_ids(user: User, db: Session) -> Optional[List[str]]:
    """Machine IDs this user may see. None means 'all machines' (SUPER_ADMIN)."""
    if user.role == SUPER_ADMIN:
        return None
    rows = db.query(Machine.machine_id).filter(Machine.company_id == user.company_id).all()
    return [r[0] for r in rows]


def scope_by_machine(query, machine_id_column, user: User, db: Session):
    """Add a filter so the query only returns rows for the user's machines."""
    ids = allowed_machine_ids(user, db)
    if ids is None:
        return query
    return query.filter(machine_id_column.in_(ids))


def ensure_machine_access(machine_id: str, user: User, db: Session) -> Machine:
    """Return the machine if the user may see it; otherwise 404."""
    machine = db.query(Machine).filter_by(machine_id=machine_id).first()
    if machine is None:
        raise HTTPException(404, f"Machine '{machine_id}' not found.")
    if user.role != SUPER_ADMIN and machine.company_id != user.company_id:
        raise HTTPException(404, f"Machine '{machine_id}' not found.")
    return machine


def can_access_machine(machine_id: str, user: User, db: Session) -> bool:
    """True if the user may see records belonging to this machine."""
    if user.role == SUPER_ADMIN:
        return True
    machine = db.query(Machine).filter_by(machine_id=machine_id).first()
    return machine is not None and machine.company_id == user.company_id
