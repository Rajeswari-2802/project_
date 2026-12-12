"""
Alerts raised by the intelligence layer.

Rules, so operators are not flooded:
  - An alert is raised only when the status is WARNING, ABNORMAL or CRITICAL
    (these already require a persistent deviation), or SENSOR_ERROR that
    persists.
  - While an alert for the machine is open (not RESOLVED), no new alert is
    created. If things get worse, the open alert is ESCALATED to the higher
    severity instead.
  - After an alert is resolved, the same machine gets no new alert of the
    same or lower severity for ALERT_COOLDOWN_MIN minutes.
  - While a machine-condition alert is open, the baseline is frozen (see engine).

Alerts go into the existing alerts table, so the existing Alerts page and
acknowledge/resolve buttons keep working. Engine alerts carry
evidence["source"] = "intelligence-engine".
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy.orm import Session

from models.alert import Alert
from services.health import config

SOURCE = "intelligence-engine"
SEVERITY_RANK = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
SENSOR_KIND = "SENSOR_ERROR"


def _is_engine(alert: Alert) -> bool:
    return isinstance(alert.evidence, dict) and alert.evidence.get("source") == SOURCE


def _kind(alert: Alert) -> str:
    return SENSOR_KIND if alert.condition == SENSOR_KIND else "CONDITION"


def open_condition_alert(machine_id: str, db: Session) -> Optional[Alert]:
    """The open machine-condition alert (not sensor error) raised by the engine, if any."""
    rows = (db.query(Alert)
            .filter(Alert.machine_id == machine_id, Alert.status != "RESOLVED")
            .order_by(Alert.timestamp.desc()).all())
    return next((a for a in rows if _is_engine(a) and _kind(a) == "CONDITION"), None)


def raise_or_escalate(machine_id: str, status: str, anomaly_score: Optional[float], assessment_id: int,
                      explanation: dict, top: list, state: str, db: Session) -> Optional[str]:
    """Returns 'created', 'escalated' or None (nothing to do)."""
    severity = config.SEVERITY_FOR_STATUS[status]
    kind = SENSOR_KIND if status == SENSOR_KIND else "CONDITION"

    rows = db.query(Alert).filter(Alert.machine_id == machine_id).order_by(Alert.timestamp.desc()).limit(50).all()
    same_kind = [a for a in rows if _is_engine(a) and _kind(a) == kind]
    open_alert = next((a for a in same_kind if a.status != "RESOLVED"), None)

    title = {
        "WARNING": f"Persistent deviation on {machine_id}",
        "ABNORMAL": f"Abnormal behaviour on {machine_id}",
        "CRITICAL": f"Critical deviation on {machine_id}",
        SENSOR_KIND: f"Sensor problem on {machine_id}",
    }[status]
    message = " ".join(explanation.get("observed", [])) or title
    evidence = {
        "source": SOURCE,
        "engine_version": config.ENGINE_VERSION,
        "assessment_id": assessment_id,
        "operating_state": state,
        "anomaly_score": round(anomaly_score, 2) if anomaly_score is not None else None,
        "top_features": top,
        "possible_causes": explanation.get("possible_causes", []),
        "note": explanation.get("note"),
    }
    action = " ".join(explanation.get("suggested_inspection", [])) or None

    if open_alert is not None:
        if SEVERITY_RANK[severity] > SEVERITY_RANK.get(open_alert.severity, 0):
            open_alert.severity = severity
            open_alert.condition = status
            open_alert.title = title
            open_alert.message = message
            open_alert.evidence = evidence
            open_alert.recommended_action = action
            open_alert.note = ((open_alert.note or "") + f" Escalated to {severity}.").strip()
            return "escalated"
        return None

    cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=config.ALERT_COOLDOWN_MIN)
    for a in same_kind:
        resolved_at = a.resolved_at.replace(tzinfo=None) if a.resolved_at else None
        if resolved_at and resolved_at >= cutoff and SEVERITY_RANK[severity] <= SEVERITY_RANK.get(a.severity, 0):
            return None

    db.add(Alert(
        machine_id=machine_id,
        timestamp=datetime.now(timezone.utc),
        severity=severity,
        condition=status,
        title=title,
        message=message,
        evidence=evidence,
        recommended_action=action,
        status="NEW",
    ))
    return "created"
