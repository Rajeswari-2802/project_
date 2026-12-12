from ml.inference.fusion import fusion_predict
from ml.inference.predict import predict as ml_predict
from datetime import datetime, timezone
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database.connection import get_db
from models.prediction import Prediction
from models.user import COMPANY_ADMIN, OPERATOR, SUPER_ADMIN, TECHNICIAN, User
from security.dependencies import (
    can_access_machine,
    ensure_machine_access,
    get_current_user,
    require_roles,
    scope_by_machine,
)


router = APIRouter(prefix="/api/predictions", tags=["Predictions"])

admin_only = require_roles(SUPER_ADMIN, COMPANY_ADMIN)


OPERATING_STATES = {"OFF", "STARTUP", "IDLE", "STEADY_RUN", "HIGH_LOAD", "STOPPING"}
CONDITIONS = {"HEALTHY", "WATCH", "WARNING", "CRITICAL"}
SEVERITIES = {"NORMAL", "LOW", "MEDIUM", "HIGH", "CRITICAL"}


# ---------- Schemas ----------

class PredictionCreate(BaseModel):
    machine_id: str = Field(..., min_length=1, max_length=50)
    timestamp: Optional[datetime] = None
    operating_state: str = Field(..., min_length=1, max_length=30)
    anomaly_score: Optional[float] = None
    condition: str = Field(..., min_length=1, max_length=30)
    severity: str = Field(..., min_length=1, max_length=30)
    health_score: Optional[float] = Field(default=None, ge=0, le=100)
    contributing_features: Dict[str, float] = Field(default_factory=dict)


class PredictionResponse(BaseModel):
    prediction_id: int
    machine_id: str
    timestamp: datetime
    operating_state: str
    anomaly_score: Optional[float] = None
    condition: str
    severity: str
    health_score: Optional[float] = None
    contributing_features: Dict[str, float] = {}

class AnalyzeResponse(BaseModel):
    prediction_id: int
    machine_id: str
    timestamp: datetime
    operating_state: str
    condition: str
    severity: str
    health_score: float
    anomaly_score: float
    is_anomaly: bool
    top_fault: str
    top_confidence: float
    fusion_probabilities: Dict[str, float]
    sensor_probabilities: Dict[str, Dict[str, float]]

    class Config:
        from_attributes = True


# ---------- Helpers ----------

def _norm_ts(ts: Optional[datetime]) -> datetime:
    if ts is None:
        return datetime.now(timezone.utc)
    if ts.tzinfo is None:
        return ts.replace(tzinfo=timezone.utc)
    return ts.astimezone(timezone.utc)


def _state(s: str) -> str:
    v = s.strip().upper()
    if v not in OPERATING_STATES:
        raise HTTPException(400, f"Invalid operating state '{s}'.")
    return v


def _condition(c: str) -> str:
    v = c.strip().upper()
    if v not in CONDITIONS:
        raise HTTPException(400, f"Invalid condition '{c}'.")
    return v


def _severity(s: str) -> str:
    v = s.strip().upper()
    if v not in SEVERITIES:
        raise HTTPException(400, f"Invalid severity '{s}'.")
    return v


def _to_dict(p: Prediction) -> dict:
    """Convert DB row to response dict, including contributing_features."""
    return {
        "prediction_id": p.id,
        "machine_id": p.machine_id,
        "timestamp": p.timestamp,
        "operating_state": p.operating_state,
        "anomaly_score": p.anomaly_score,
        "condition": p.condition,
        "severity": p.severity,
        "health_score": p.health_score,
        "contributing_features": {
            "prob_healthy": p.prob_healthy or 0,
            "prob_bearing": p.prob_bearing or 0,
            "prob_misalignment": p.prob_misalignment or 0,
            "prob_imbalance": p.prob_imbalance or 0,
            "prob_loosening": p.prob_loosening or 0,
            "prob_electrical": p.prob_electrical or 0,
        },
    }


# ---------- Endpoints ----------

@router.post("", response_model=PredictionResponse, status_code=201)
def create_prediction(payload: PredictionCreate, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    ensure_machine_access(payload.machine_id, user, db)
    p = Prediction(
        machine_id=payload.machine_id,
        timestamp=_norm_ts(payload.timestamp),
        operating_state=_state(payload.operating_state),
        anomaly_score=payload.anomaly_score,
        condition=_condition(payload.condition),
        severity=_severity(payload.severity),
        health_score=payload.health_score,
        prob_healthy=payload.contributing_features.get("prob_healthy"),
        prob_bearing=payload.contributing_features.get("prob_bearing"),
        prob_misalignment=payload.contributing_features.get("prob_misalignment"),
        prob_imbalance=payload.contributing_features.get("prob_imbalance"),
        prob_loosening=payload.contributing_features.get("prob_loosening"),
        prob_electrical=payload.contributing_features.get("prob_electrical"),
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    return _to_dict(p)


@router.get("", response_model=List[PredictionResponse])
def list_predictions(
    machine_id: Optional[str] = Query(default=None),
    condition: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=5000),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    q = scope_by_machine(db.query(Prediction), Prediction.machine_id, user, db)
    if machine_id:
        q = q.filter(Prediction.machine_id == machine_id)
    if condition:
        q = q.filter(Prediction.condition == _condition(condition))
    if severity:
        q = q.filter(Prediction.severity == _severity(severity))
    rows = q.order_by(Prediction.timestamp.desc()).limit(limit).all()
    return [_to_dict(p) for p in rows]


@router.get("/count")
def count_predictions(
    machine_id: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    q = scope_by_machine(db.query(Prediction), Prediction.machine_id, user, db)
    if machine_id:
        q = q.filter(Prediction.machine_id == machine_id)
    return {"count": q.count()}


@router.get("/machine/{machine_id}", response_model=List[PredictionResponse])
def get_machine_predictions(
    machine_id: str,
    limit: int = Query(default=100, ge=1, le=5000),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ensure_machine_access(machine_id, user, db)
    rows = (
        db.query(Prediction)
        .filter(Prediction.machine_id == machine_id)
        .order_by(Prediction.timestamp.desc())
        .limit(limit)
        .all()
    )
    return [_to_dict(p) for p in rows]


@router.get("/machine/{machine_id}/latest", response_model=PredictionResponse)
def get_latest(machine_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ensure_machine_access(machine_id, user, db)
    p = (
        db.query(Prediction)
        .filter(Prediction.machine_id == machine_id)
        .order_by(Prediction.timestamp.desc())
        .first()
    )
    if not p:
        raise HTTPException(404, f"No prediction available for machine '{machine_id}'.")
    return _to_dict(p)


@router.get("/machine/{machine_id}/summary")
def get_summary(machine_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ensure_machine_access(machine_id, user, db)
    rows = (
        db.query(Prediction)
        .filter(Prediction.machine_id == machine_id)
        .order_by(Prediction.timestamp.desc())
        .all()
    )
    if not rows:
        raise HTTPException(404, f"No prediction data for machine '{machine_id}'.")

    latest = rows[0]
    condition_counts = {c: 0 for c in CONDITIONS}
    for r in rows:
        if r.condition in condition_counts:
            condition_counts[r.condition] += 1

    return {
        "machine_id": machine_id,
        "score": latest.health_score,
        "condition": latest.condition,
        "severity": latest.severity,
        "operating_state": latest.operating_state,
        "anomaly_score": latest.anomaly_score,
        "latest_timestamp": latest.timestamp,
        "prediction_count": len(rows),
        "condition_counts": condition_counts,
    }


@router.get("/{prediction_id}", response_model=PredictionResponse)
def get_prediction(prediction_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = db.query(Prediction).filter_by(id=prediction_id).first()
    if not p or not can_access_machine(p.machine_id, user, db):
        raise HTTPException(404, f"Prediction '{prediction_id}' not found.")
    return _to_dict(p)
# ---------- Auto ML prediction ----------

@router.post("/auto", response_model=PredictionResponse, status_code=201)
def auto_predict(
    machine_id: str = Query(...),
    features: Dict[str, float] = None,
    db: Session = Depends(get_db),
    user: User = Depends(admin_only),
):
    """
    Run the two-stage ML pipeline and store the result.

    Example body:
    {
      "vibration_rms": 3.8, "vibration_peak": 10.5, "crest_factor": 4.6,
      ...
    }
    """
    ensure_machine_access(machine_id, user, db)
    if not features:
        raise HTTPException(400, "Provide feature dict in body.")

    result = ml_predict(features)

    p = Prediction(
        machine_id=machine_id,
        timestamp=datetime.now(timezone.utc),
        operating_state="STEADY_RUN",
        anomaly_score=result["anomaly_score"],
        condition=result["condition"],
        severity="LOW" if result["condition"] == "HEALTHY" else "MEDIUM",
        health_score=result["health_score"],
        prob_healthy=result["fault_probabilities"].get("HEALTHY"),
        prob_bearing=result["fault_probabilities"].get("BEARING"),
        prob_misalignment=result["fault_probabilities"].get("MISALIGNMENT"),
        prob_imbalance=result["fault_probabilities"].get("IMBALANCE"),
        prob_loosening=result["fault_probabilities"].get("LOOSENING"),
        prob_electrical=result["fault_probabilities"].get("ELECTRICAL"),
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    return _to_dict(p)
# ============================================================
# FULL ML PIPELINE — 4 sensor models + fusion + anomaly
# ============================================================

@router.post("/analyze", response_model=AnalyzeResponse, status_code=201)
def analyze_machine(
    machine_id: str = Query(..., description="Machine ID"),
    features: Dict[str, float] = None,
    db: Session = Depends(get_db),
    user: User = Depends(admin_only),
):
    """
    Run the complete SUMA-TEX ML pipeline:

        24 raw features
            ↓
        4 per-sensor models (vibration, acoustic, thermal, current)
            ↓
        Fusion meta-learner
            ↓
        Final diagnosis + health score
            ↓
        Stored in database
    """
    ensure_machine_access(machine_id, user, db)
    if not features:
        raise HTTPException(400, "Provide feature dict in body.")

    result = fusion_predict(features)

    fusion_probs = result["fusion_probabilities"]

    p = Prediction(
        machine_id=machine_id,
        timestamp=datetime.now(timezone.utc),
        operating_state="STEADY_RUN",
        anomaly_score=result["anomaly_score"],
        condition=result["condition"],
        severity="LOW" if result["condition"] == "HEALTHY" else "MEDIUM",
        health_score=result["health_score"],
        prob_healthy=fusion_probs.get("HEALTHY"),
        prob_bearing=fusion_probs.get("BEARING"),
        prob_misalignment=fusion_probs.get("MISALIGNMENT"),
        prob_imbalance=fusion_probs.get("IMBALANCE"),
        prob_loosening=fusion_probs.get("LOOSENING"),
        prob_electrical=fusion_probs.get("ELECTRICAL"),
    )
    db.add(p)
    db.commit()
    db.refresh(p)

    return {
        "prediction_id": p.id,
        "machine_id": machine_id,
        "timestamp": p.timestamp,
        "operating_state": p.operating_state,
        "condition": result["condition"],
        "severity": p.severity,
        "health_score": result["health_score"],
        "anomaly_score": result["anomaly_score"],
        "is_anomaly": result["is_anomaly"],
        "top_fault": result["top_fault"],
        "top_confidence": result["top_confidence"],
        "fusion_probabilities": result["fusion_probabilities"],
        "sensor_probabilities": result["sensor_probabilities"],
    }