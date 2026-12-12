"""
Machine condition from the intelligence layer (Paper 2), for the dashboard.

    GET  /api/health/overview                         every machine the user may see
    GET  /api/health/machine/{id}/latest              newest assessment
    GET  /api/health/machine/{id}/history?minutes=60  assessments for charts
    GET  /api/health/machine/{id}/baseline            learning progress / version per state
    POST /api/health/machine/{id}/baseline/reset      re-learn after maintenance (admin, technician)
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from api.telemetry import machine_connection
from database.connection import get_db
from models.assessment import ConditionAssessment
from models.baseline import MachineBaseline
from models.machine import Machine
from models.user import COMPANY_ADMIN, SUPER_ADMIN, TECHNICIAN, User
from security.dependencies import ensure_machine_access, get_current_user, require_roles
from services.health import config
from services.health.engine import reset_baselines

router = APIRouter(prefix="/api/health", tags=["Machine health (intelligence layer)"])

can_reset = require_roles(SUPER_ADMIN, COMPANY_ADMIN, TECHNICIAN)


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _dict(a: ConditionAssessment, full: bool = True) -> dict:
    d = {
        "assessment_id": a.id,
        "machine_id": a.machine_id,
        "timestamp": a.timestamp,
        "mode": a.mode,
        "operating_state": a.operating_state,
        "state_stable": bool(a.state_stable),
        "status": a.status,
        "anomaly_score": a.anomaly_score,
        "health_indicator": a.health_indicator,
        "health_indicator_label": "Prototype health indicator (not remaining life)",
        "persistence": f"{a.persistence}/{config.PERSIST_WINDOW}",
        "agreeing_modalities": a.agreeing_modalities,
        "modality_scores": a.modality_scores,
        "baseline_version": a.baseline_version,
        "engine_version": a.engine_version,
        "baseline_progress": a.baseline_progress,
    }
    if full:
        d.update({
            "feature_score": a.feature_score,
            "top_features": a.top_features,
            "explanation": a.explanation,
            "z_scores": a.z_scores,
            "missing_features": a.missing_features,
            "feature_record_id": a.feature_record_id,
        })
    return d


def _latest(machine_id: str, db: Session) -> Optional[ConditionAssessment]:
    return (db.query(ConditionAssessment)
            .filter(ConditionAssessment.machine_id == machine_id)
            .order_by(ConditionAssessment.timestamp.desc(), ConditionAssessment.id.desc())
            .first())


@router.get("/config")
def engine_config(user: User = Depends(get_current_user)):
    """The engine's current (provisional) thresholds, so the dashboard shows the real values."""
    return {
        "engine_version": config.ENGINE_VERSION,
        "provisional": True,
        "thresholds": {"warning": config.T_WARN, "abnormal": config.T_ABNORMAL,
                       "critical": config.T_CRITICAL, "sensor_agrees": config.MODALITY_FLAG},
        "persistence": {"window": config.PERSIST_WINDOW, "min_flagged": config.PERSIST_MIN},
        "health_zero_at": config.HEALTH_ZERO_AT,
        "operating_state_current_a": {"off_below": config.OFF_MAX_CURRENT_A,
                                      "idle_below": config.IDLE_MAX_CURRENT_A,
                                      "high_load_from": config.HIGH_LOAD_MIN_CURRENT_A},
        "baseline_windows_needed": config.MIN_BASELINE_SAMPLES,
        "alert_cooldown_min": config.ALERT_COOLDOWN_MIN,
    }


@router.get("/overview")
def overview(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = db.query(Machine).filter(Machine.active.is_(True))
    if user.role != SUPER_ADMIN:
        q = q.filter(Machine.company_id == user.company_id)

    machines = []
    for m in q.order_by(Machine.machine_id).all():
        latest = _latest(m.machine_id, db)
        machines.append({
            "machine_id": m.machine_id,
            "machine_type": m.machine_type,
            "location": m.location,
            "connection": machine_connection(m.machine_id, db),
            "condition": _dict(latest, full=False) if latest else None,
        })

    statuses = [x["condition"]["status"] for x in machines if x["condition"]]
    connections = [x["connection"]["connection"] for x in machines]
    return {
        "summary": {
            "total": len(machines),
            "online": connections.count("ONLINE"),
            "offline_or_delayed": sum(c in ("OFFLINE", "DATA_DELAYED") for c in connections),
            "normal": statuses.count("NORMAL"),
            "warning": statuses.count("WARNING"),
            "abnormal_or_critical": statuses.count("ABNORMAL") + statuses.count("CRITICAL"),
            "sensor_error": statuses.count("SENSOR_ERROR"),
            "learning": statuses.count("INSUFFICIENT_DATA"),
        },
        "machines": machines,
    }


@router.get("/machine/{machine_id}/latest")
def latest(machine_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ensure_machine_access(machine_id, user, db)
    a = _latest(machine_id, db)
    if a is None:
        raise HTTPException(404, f"No assessment yet for '{machine_id}'. Is its device sending data?")
    return _dict(a)


@router.get("/machine/{machine_id}/history")
def history(
    machine_id: str,
    minutes: int = Query(default=60, ge=1, le=7 * 24 * 60),
    limit: int = Query(default=1800, ge=1, le=10000),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ensure_machine_access(machine_id, user, db)
    rows = (db.query(ConditionAssessment)
            .filter(ConditionAssessment.machine_id == machine_id,
                    ConditionAssessment.timestamp >= _now() - timedelta(minutes=minutes))
            .order_by(ConditionAssessment.timestamp.desc())
            .limit(limit).all())
    return [_dict(a, full=False) for a in reversed(rows)]


@router.get("/machine/{machine_id}/baseline")
def baseline_status(machine_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ensure_machine_access(machine_id, user, db)
    rows = {r.operating_state: r for r in db.query(MachineBaseline).filter_by(machine_id=machine_id).all()}
    out = []
    for state in config.ASSESSED_STATES:
        r = rows.get(state)
        out.append({
            "operating_state": state,
            "status": r.status if r else "NOT_STARTED",
            "version": r.version if r else 0,
            "samples": r.samples if r else 0,
            "needed": config.MIN_BASELINE_SAMPLES[state],
            "updated_at": r.updated_at if r else None,
            "means": {n: round(s["mean"], 4) for n, s in (r.stats if r else {}).items()},
        })
    return {"machine_id": machine_id, "engine_version": config.ENGINE_VERSION, "states": out}


@router.post("/machine/{machine_id}/baseline/reset")
def reset_baseline(machine_id: str, db: Session = Depends(get_db), user: User = Depends(can_reset)):
    """Use after maintenance or a sensor move: the machine's 'normal' has changed and must be re-learned."""
    ensure_machine_access(machine_id, user, db)
    n = reset_baselines(machine_id, db)
    db.commit()
    return {"machine_id": machine_id, "baselines_reset": n,
            "message": "Baselines cleared. The machine will re-learn its normal behaviour from new data."}
