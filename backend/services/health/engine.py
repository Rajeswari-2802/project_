"""
SUMA-TEX intelligence engine: runs once for every feature window received.

Pipeline (Paper 2, Fig. 2):

    feature window (already quality-checked, Step 4)
      -> operating state (IDLE / RUN / HIGH_LOAD) and whether it is stable
      -> this machine's baseline for that state
           LEARNING: learn from the window, report INSUFFICIENT_DATA
           READY:    compute deviations ->
      -> z-scores, per-sensor scores, fused anomaly score, agreeing sensors
      -> persistence over the last 5 windows -> status
      -> prototype health indicator + top features + explanation
      -> store ConditionAssessment (full traceability record)
      -> raise / escalate alert if needed
      -> adapt the baseline only if everything is clearly normal
"""

import copy
from typing import List, Optional

from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from models.assessment import ConditionAssessment
from models.baseline import BaselineVersion, MachineBaseline
from models.feature_record import FeatureRecord
from services.health import config
from services.health.baseline import adapt, freeze_reference, learn
from services.health.deviation import compute_deviation
from services.health.health_indicator import decide_status, health_indicator
from services.health.operating_state import classify_state, is_stable
from services.maintenance.alert_service import open_condition_alert, raise_or_escalate
from services.maintenance.explanation import explain, top_features


def _recent(machine_id: str, db: Session, n: int) -> List[ConditionAssessment]:
    return (db.query(ConditionAssessment)
            .filter(ConditionAssessment.machine_id == machine_id)
            .order_by(ConditionAssessment.timestamp.desc(), ConditionAssessment.id.desc())
            .limit(n).all())


def _baseline(machine_id: str, state: str, db: Session) -> MachineBaseline:
    row = db.query(MachineBaseline).filter_by(machine_id=machine_id, operating_state=state).first()
    if row is None:
        row = MachineBaseline(machine_id=machine_id, operating_state=state, status="LEARNING",
                              version=0, samples=0, adaptations=0, stats={})
        db.add(row)
        db.flush()
    return row


def _snapshot(row: MachineBaseline, reason: str, db: Session) -> None:
    db.add(BaselineVersion(machine_id=row.machine_id, operating_state=row.operating_state,
                           version=row.version, samples=row.samples, reason=reason,
                           stats=copy.deepcopy(row.stats)))


def _round(v: Optional[float], d: int = 3) -> Optional[float]:
    return None if v is None else round(v, d)


def assess(record: FeatureRecord, db: Session) -> ConditionAssessment:
    features = record.features
    missing = list(record.missing_features or [])
    state = classify_state(features.get("current_rms"))

    previous = _recent(record.machine_id, db, config.PERSIST_WINDOW - 1)
    stable = is_stable(state, [p.operating_state for p in previous])

    a = ConditionAssessment(
        machine_id=record.machine_id,
        feature_record_id=record.id,
        timestamp=record.window_end,
        mode=record.mode,
        operating_state=state,
        state_stable=int(stable),
        engine_version=config.ENGINE_VERSION,
        missing_features=missing,
        modality_scores={}, agreeing_modalities=[], z_scores={}, top_features=[], explanation={},
        flagged=0, persistence=0,
    )

    # ---- Motor off: nothing to assess ----
    if state == "OFF":
        a.status = "MACHINE_OFF"
        db.add(a)
        db.flush()
        return a

    # ---- Current missing: cannot choose a baseline ----
    if state == "UNKNOWN":
        a.status = "SENSOR_ERROR"
        a.explanation = explain("SENSOR_ERROR", [], state, missing)
        db.add(a)
        db.flush()
        _maybe_sensor_alert(a, previous, db)
        return a

    row = _baseline(record.machine_id, state, db)
    needed = config.MIN_BASELINE_SAMPLES[state]

    # ---- Baseline still learning ----
    if row.status == "LEARNING":
        if stable and learn(row.stats, features) > 0:
            row.samples += 1
            flag_modified(row, "stats")
        if row.samples >= needed:
            row.status, row.version, row.adaptations = "READY", 1, 0
            freeze_reference(row.stats)
            flag_modified(row, "stats")
            _snapshot(row, "READY", db)
        a.status = "SENSOR_ERROR" if record.quality_status == "SENSOR_ERROR" else "INSUFFICIENT_DATA"
        a.baseline_progress = {"samples": row.samples, "needed": needed}
        if a.status == "SENSOR_ERROR":
            a.explanation = explain("SENSOR_ERROR", [], state, missing)
        db.add(a)
        db.flush()
        return a

    # ---- Baseline ready: score this window ----
    dev = compute_deviation(features, row.stats, needed)
    # Only windows in a STABLE state can count towards an alarm. A window at a
    # load change (or one whose current sits right on a state boundary) may be
    # compared with the wrong state's baseline; it is still scored and stored,
    # but it cannot raise an alarm by itself (Paper 2, Section III-B).
    flagged = stable and dev.anomaly_score is not None and dev.anomaly_score >= config.T_WARN
    persistence = int(flagged) + sum(p.flagged for p in previous)

    if record.quality_status == "SENSOR_ERROR" or dev.anomaly_score is None:
        status = "SENSOR_ERROR"
    else:
        status = decide_status(dev.anomaly_score, persistence, dev.agreeing)

    top = top_features(dev.z, features, row.stats)
    a.baseline_version = row.version
    a.status = status
    a.anomaly_score = _round(dev.anomaly_score)
    a.feature_score = _round(dev.feature_score)
    a.health_indicator = health_indicator(dev.anomaly_score)
    a.flagged = int(flagged)
    a.persistence = persistence
    a.modality_scores = {m: _round(v) for m, v in dev.modality_scores.items()}
    a.agreeing_modalities = dev.agreeing
    a.z_scores = {n: _round(v) for n, v in dev.z.items()}
    a.top_features = [{**t, "baseline_mean": _round(t["baseline_mean"], 4)} for t in top]
    a.explanation = explain(status, a.top_features, state, missing)
    db.add(a)
    db.flush()

    # ---- Alerts ----
    if status in ("WARNING", "ABNORMAL", "CRITICAL"):
        raise_or_escalate(record.machine_id, status, dev.anomaly_score, a.id, a.explanation,
                          a.top_features, state, db)
    elif status == "SENSOR_ERROR":
        _maybe_sensor_alert(a, previous, db)

    # ---- Controlled baseline adaptation (Paper 2, Section IV-C) ----
    safe = (stable and status == "NORMAL" and record.quality_status == "OK"
            and dev.anomaly_score is not None and dev.anomaly_score <= config.ADAPT_MAX_ANOMALY
            and open_condition_alert(record.machine_id, db) is None)
    if safe and adapt(row.stats, features) > 0:
        flag_modified(row, "stats")
        row.samples += 1
        row.adaptations += 1
        if row.adaptations >= config.SNAPSHOT_EVERY:
            row.version += 1
            row.adaptations = 0
            _snapshot(row, "ADAPTED", db)

    return a


def _maybe_sensor_alert(a: ConditionAssessment, previous: List[ConditionAssessment], db: Session) -> None:
    errors = 1 + sum(p.status == "SENSOR_ERROR" for p in previous)
    if errors >= config.PERSIST_MIN:
        raise_or_escalate(a.machine_id, "SENSOR_ERROR", None, a.id, a.explanation, [], a.operating_state, db)


def reset_baselines(machine_id: str, db: Session) -> int:
    """Forget the learned baselines (e.g. after maintenance). Old versions stay in baseline_versions."""
    rows = db.query(MachineBaseline).filter_by(machine_id=machine_id).all()
    for row in rows:
        if row.status == "READY":
            _snapshot(row, "RESET", db)
        db.delete(row)
    return len(rows)
