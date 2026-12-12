from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database.connection import get_db
from models.alert import Alert
from models.user import COMPANY_ADMIN, OPERATOR, SUPER_ADMIN, TECHNICIAN, User
from security.dependencies import (
    can_access_machine,
    ensure_machine_access,
    get_current_user,
    require_roles,
    scope_by_machine,
)


router = APIRouter(prefix="/api/alerts", tags=["Alerts"])

admin_only = require_roles(SUPER_ADMIN, COMPANY_ADMIN)


SEVERITIES = {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
STATUSES = {"NEW", "ACKNOWLEDGED", "RESOLVED"}


# ---------- Schemas ----------

class AlertCreate(BaseModel):
    machine_id: str = Field(..., min_length=1, max_length=50)
    timestamp: Optional[datetime] = None
    severity: str = Field(..., min_length=1, max_length=30)
    condition: str = Field(..., min_length=1, max_length=50)
    title: str = Field(..., min_length=1, max_length=150)
    message: str = Field(..., min_length=1, max_length=1000)
    evidence: Dict[str, Any] = Field(default_factory=dict)
    recommended_action: Optional[str] = Field(default=None, max_length=1000)


class AlertUpdate(BaseModel):
    status: Optional[str] = None
    note: Optional[str] = None


class AlertResponse(BaseModel):
    alert_id: int
    machine_id: str
    timestamp: datetime
    severity: str
    condition: str
    title: str
    message: str
    evidence: Dict[str, Any] = {}
    recommended_action: Optional[str] = None
    status: str
    acknowledged_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    note: Optional[str] = None


# ---------- Helpers ----------

def _norm_ts(ts: Optional[datetime]) -> datetime:
    if ts is None:
        return datetime.now(timezone.utc)
    if ts.tzinfo is None:
        return ts.replace(tzinfo=timezone.utc)
    return ts.astimezone(timezone.utc)


def _sev(s: str) -> str:
    v = s.strip().upper()
    if v not in SEVERITIES:
        raise HTTPException(400, f"Invalid severity '{s}'.")
    return v


def _status(s: str) -> str:
    v = s.strip().upper()
    if v not in STATUSES:
        raise HTTPException(400, f"Invalid status '{s}'.")
    return v


def _to_dict(a: Alert) -> dict:
    return {
        "alert_id": a.id,
        "machine_id": a.machine_id,
        "timestamp": a.timestamp,
        "severity": a.severity,
        "condition": a.condition,
        "title": a.title,
        "message": a.message,
        "evidence": a.evidence or {},
        "recommended_action": a.recommended_action,
        "status": a.status,
        "acknowledged_at": a.acknowledged_at,
        "resolved_at": a.resolved_at,
        "note": a.note,
    }


# ---------- Endpoints ----------

@router.post("", response_model=AlertResponse, status_code=201)
def create_alert(payload: AlertCreate, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    ensure_machine_access(payload.machine_id, user, db)
    a = Alert(
        machine_id=payload.machine_id,
        timestamp=_norm_ts(payload.timestamp),
        severity=_sev(payload.severity),
        condition=payload.condition.strip().upper(),
        title=payload.title,
        message=payload.message,
        evidence=payload.evidence,
        recommended_action=payload.recommended_action,
        status="NEW",
    )
    db.add(a)
    db.commit()
    db.refresh(a)
    return _to_dict(a)


@router.get("", response_model=List[AlertResponse])
def list_alerts(
    machine_id: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    active_only: bool = Query(default=False),
    limit: int = Query(default=100, ge=1, le=5000),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    q = scope_by_machine(db.query(Alert), Alert.machine_id, user, db)
    if machine_id:
        q = q.filter(Alert.machine_id == machine_id)
    if severity:
        q = q.filter(Alert.severity == _sev(severity))
    if status:
        q = q.filter(Alert.status == _status(status))
    if active_only:
        q = q.filter(Alert.status != "RESOLVED")
    rows = q.order_by(Alert.timestamp.desc()).limit(limit).all()
    return [_to_dict(a) for a in rows]


@router.get("/count")
def count_alerts(
    machine_id: Optional[str] = Query(default=None),
    active_only: bool = Query(default=False),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    q = scope_by_machine(db.query(Alert), Alert.machine_id, user, db)
    if machine_id:
        q = q.filter(Alert.machine_id == machine_id)
    if active_only:
        q = q.filter(Alert.status != "RESOLVED")
    return {"count": q.count()}


@router.get("/{alert_id}", response_model=AlertResponse)
def get_alert(alert_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = db.query(Alert).filter_by(id=alert_id).first()
    if not a or not can_access_machine(a.machine_id, user, db):
        raise HTTPException(404, f"Alert '{alert_id}' not found.")
    return _to_dict(a)


@router.patch("/{alert_id}", response_model=AlertResponse)
def update_alert(
    alert_id: int,
    payload: AlertUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    a = db.query(Alert).filter_by(id=alert_id).first()
    if not a or not can_access_machine(a.machine_id, user, db):
        raise HTTPException(404, f"Alert '{alert_id}' not found.")

    # Operators may acknowledge an alert; resolving it needs a technician or admin.
    if user.role == OPERATOR and payload.status is not None and _status(payload.status) != "ACKNOWLEDGED":
        raise HTTPException(403, "Operators can only acknowledge alerts.")

    now = datetime.now(timezone.utc)

    if payload.status is not None:
        new_status = _status(payload.status)
        a.status = new_status
        if new_status == "ACKNOWLEDGED" and a.acknowledged_at is None:
            a.acknowledged_at = now
        elif new_status == "RESOLVED" and a.resolved_at is None:
            a.resolved_at = now

    if payload.note is not None:
        a.note = payload.note

    db.commit()
    db.refresh(a)
    return _to_dict(a)


@router.get("/machine/{machine_id}", response_model=List[AlertResponse])
def get_machine_alerts(
    machine_id: str,
    active_only: bool = Query(default=False),
    limit: int = Query(default=100, ge=1, le=5000),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ensure_machine_access(machine_id, user, db)
    q = db.query(Alert).filter(Alert.machine_id == machine_id)
    if active_only:
        q = q.filter(Alert.status != "RESOLVED")
    rows = q.order_by(Alert.timestamp.desc()).limit(limit).all()
    return [_to_dict(a) for a in rows]


@router.get("/machine/{machine_id}/latest", response_model=AlertResponse)
def get_latest_machine_alert(machine_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ensure_machine_access(machine_id, user, db)
    a = (
        db.query(Alert)
        .filter(Alert.machine_id == machine_id)
        .order_by(Alert.timestamp.desc())
        .first()
    )
    if not a:
        raise HTTPException(404, f"No alerts for machine '{machine_id}'.")
    return _to_dict(a)


@router.delete("/{alert_id}", response_model=AlertResponse)
def delete_alert(alert_id: int, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    a = db.query(Alert).filter_by(id=alert_id).first()
    if not a or not can_access_machine(a.machine_id, user, db):
        raise HTTPException(404, f"Alert '{alert_id}' not found.")
    data = _to_dict(a)
    db.delete(a)
    db.commit()
    return data