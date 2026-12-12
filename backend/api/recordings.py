"""
Labelled recording sessions, used to collect real experiment data.

Typical use on the test rig:
    1. POST /api/recordings/start {"machine_id": "RIG-01", "label": "NORMAL"}
    2. let it run (for example 10 minutes)
    3. POST /api/recordings/{id}/stop
    4. add a fault (e.g. a small mass on a fan blade), then start a new
       recording with label "IMBALANCE", and stop it again
Then export a dataset with:  python -m ml.datasets.export_recordings
"""

from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database.connection import get_db
from models.feature_record import FeatureRecord
from models.recording import RECORDING_LABELS, Recording
from models.user import COMPANY_ADMIN, SUPER_ADMIN, TECHNICIAN, User
from security.dependencies import (
    can_access_machine, ensure_machine_access, get_current_user, require_roles, scope_by_machine,
)

router = APIRouter(prefix="/api/recordings", tags=["Recordings (labelled experiments)"])

recorders = require_roles(SUPER_ADMIN, COMPANY_ADMIN, TECHNICIAN)


class RecordingStart(BaseModel):
    machine_id: str = Field(..., min_length=1, max_length=50)
    label: str
    severity: Optional[str] = Field(default=None, max_length=30)
    notes: Optional[str] = Field(default=None, max_length=2000)


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _dict(r: Recording, db: Session) -> dict:
    q = db.query(FeatureRecord).filter(FeatureRecord.machine_id == r.machine_id,
                                       FeatureRecord.window_end >= r.started_at)
    if r.ended_at is not None:
        q = q.filter(FeatureRecord.window_end <= r.ended_at)
    return {
        "recording_id": r.id, "machine_id": r.machine_id, "label": r.label, "severity": r.severity,
        "notes": r.notes, "started_at": r.started_at, "ended_at": r.ended_at,
        "active": r.ended_at is None, "created_by": r.created_by,
        "windows": q.count(),
        "real_windows": q.filter(FeatureRecord.mode == "REAL").count(),
    }


@router.post("/start", status_code=201)
def start(payload: RecordingStart, db: Session = Depends(get_db), user: User = Depends(recorders)):
    ensure_machine_access(payload.machine_id, user, db)
    label = payload.label.strip().upper()
    if label not in RECORDING_LABELS:
        raise HTTPException(400, f"label must be one of {RECORDING_LABELS}")
    if db.query(Recording).filter_by(machine_id=payload.machine_id, ended_at=None).first():
        raise HTTPException(409, f"A recording is already running on {payload.machine_id}. Stop it first.")
    r = Recording(machine_id=payload.machine_id, label=label, severity=payload.severity,
                  notes=payload.notes, started_at=_now(), created_by=user.email)
    db.add(r)
    db.commit()
    db.refresh(r)
    return _dict(r, db)


@router.post("/{recording_id}/stop")
def stop(recording_id: int, db: Session = Depends(get_db), user: User = Depends(recorders)):
    r = db.query(Recording).filter_by(id=recording_id).first()
    if r is None or not can_access_machine(r.machine_id, user, db):
        raise HTTPException(404, "Recording not found.")
    if r.ended_at is not None:
        raise HTTPException(409, "This recording is already stopped.")
    r.ended_at = _now()
    db.commit()
    db.refresh(r)
    return _dict(r, db)


@router.get("")
def list_recordings(
    machine_id: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    q = scope_by_machine(db.query(Recording), Recording.machine_id, user, db)
    if machine_id:
        q = q.filter(Recording.machine_id == machine_id)
    return [_dict(r, db) for r in q.order_by(Recording.started_at.desc()).all()]


@router.get("/labels", response_model=List[str])
def labels():
    return RECORDING_LABELS
