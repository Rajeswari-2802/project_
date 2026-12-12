"""
Telemetry: where the ESP32-S3 sends its 17-feature vector (payload v1).

    POST /api/telemetry                           device -> backend (X-Device-Key header)
    GET  /api/telemetry/machine/{id}              feature history   (logged-in users)
    GET  /api/telemetry/machine/{id}/latest       newest vector
    GET  /api/telemetry/machine/{id}/status       device online / delayed / offline + sensor health

The dashboard must keep these situations apart (requirements brief, section 18):
device online, device offline, data delayed, sensor disconnected, and
machine abnormality. This module covers the first four. Machine abnormality
comes from the intelligence layer (Step 5).
"""

import logging
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response, status
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database.connection import get_db
from models.device import Device
from models.feature_record import FeatureRecord
from models.user import User
from schemas.telemetry import TelemetryAck, TelemetryV1
from security.dependencies import ensure_machine_access, get_current_user
from security.device_keys import device_key_matches
from services.features.feature_spec import (
    FEATURE_NAMES, FEATURE_SPEC_VERSION, FEATURES, OBSERVATION_PERIOD_S, SAMPLING,
)
from services.preprocessing.validation import validate_feature_vector
from services.health import engine

log = logging.getLogger("suma-tex.telemetry")


router = APIRouter(prefix="/api/telemetry", tags=["Telemetry (ESP32)"])

# Connection status thresholds, based on one vector every OBSERVATION_PERIOD_S (2 s).
ONLINE_WITHIN_S = 5 * OBSERVATION_PERIOD_S     # 10 s: allows a few late or lost packets
DELAYED_WITHIN_S = 30 * OBSERVATION_PERIOD_S   # 60 s: after this the device counts as offline
MAX_CLOCK_AHEAD = timedelta(minutes=5)         # reject timestamps from a badly wrong device clock


def _utc_naive(dt: datetime) -> datetime:
    """Store every time as UTC without timezone info (SQLite cannot keep timezones)."""
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _record_dict(r: FeatureRecord) -> dict:
    return {
        "record_id": r.id,
        "machine_id": r.machine_id,
        "device_id": r.device_id,
        "seq": r.seq,
        "window_start": r.window_start,
        "window_end": r.window_end,
        "received_at": r.received_at,
        "mode": r.mode,
        "feature_spec_version": r.feature_spec_version,
        "features": r.features,
        "sensor_quality": r.sensor_quality,
        "missing_features": r.missing_features,
        "invalid_features": r.invalid_features,
        "quality_status": r.quality_status,
    }


# ====================================================================
# DEVICE -> BACKEND
# ====================================================================

@router.post("", response_model=TelemetryAck, status_code=201)
def ingest_telemetry(
    payload: TelemetryV1,
    response: Response,
    x_device_key: Optional[str] = Header(default=None, alias="X-Device-Key"),
    db: Session = Depends(get_db),
):
    # 1. Who is sending? Same error for "unknown device" and "wrong key".
    device = db.query(Device).filter_by(device_id=payload.device_id).first()
    if device is None or x_device_key is None or not device_key_matches(x_device_key, device.key_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Unknown device or wrong device key.")
    if not device.active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This device has been disabled.")

    # 2. A device may only report for the machine it is attached to.
    if payload.machine_id != device.machine_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN,
                            f"Device '{device.device_id}' is registered to '{device.machine_id}', "
                            f"not '{payload.machine_id}'.")

    # 3. Sanity-check the device clock.
    window_start = _utc_naive(payload.window_start)
    window_end = _utc_naive(payload.window_end)
    now = _now()
    if window_end > now + MAX_CLOCK_AHEAD:
        raise HTTPException(422, "window_end is in the future. Check the ESP32 clock (NTP).")

    # 4. Duplicate (Wi-Fi retry of a message we already stored)?
    existing = (
        db.query(FeatureRecord)
        .filter_by(device_id=device.device_id, seq=payload.seq, window_start=window_start)
        .first()
    )
    if existing is not None:
        response.status_code = status.HTTP_200_OK
        return {"status": "duplicate", "record_id": existing.id}

    # 5. Data-quality checks: missing/invalid values become NULL, never zero.
    result = validate_feature_vector(payload.features, payload.quality)

    record = FeatureRecord(
        machine_id=device.machine_id,
        device_id=device.device_id,
        seq=payload.seq,
        window_start=window_start,
        window_end=window_end,
        received_at=now,
        mode=payload.mode,
        schema_version=payload.schema_version,
        feature_spec_version=FEATURE_SPEC_VERSION,
        firmware_version=payload.firmware_version,
        features=result.features,
        sensor_quality=result.sensor_quality,
        missing_features=result.missing,
        invalid_features=result.invalid,
        quality_status=result.quality_status,
    )
    db.add(record)

    device.last_seen_at = now
    device.last_seq = payload.seq if device.last_seq is None else max(device.last_seq, payload.seq)
    if payload.firmware_version:
        device.firmware_version = payload.firmware_version

    try:
        db.commit()
    except IntegrityError:
        # Two copies of the same message arrived at the same moment.
        db.rollback()
        response.status_code = status.HTTP_200_OK
        return {"status": "duplicate"}
    db.refresh(record)

    # 6. Intelligence layer (Step 5). The window is already safely stored, so an
    #    engine error never loses data; it is logged and the device still gets 201.
    condition_status, health = None, None
    try:
        assessment = engine.assess(record, db)
        db.commit()
        condition_status, health = assessment.status, assessment.health_indicator
    except Exception:
        db.rollback()
        log.exception("Intelligence engine failed for record %s", record.id)

    return {
        "status": "stored",
        "record_id": record.id,
        "quality_status": result.quality_status,
        "missing_features": result.missing,
        "invalid_features": result.invalid,
        "condition_status": condition_status,
        "health_indicator": health,
    }


# ====================================================================
# DASHBOARD -> BACKEND (logged-in users, company-scoped)
# ====================================================================

@router.get("/machine/{machine_id}")
def feature_history(
    machine_id: str,
    minutes: Optional[int] = Query(default=None, ge=1, le=7 * 24 * 60,
                                   description="Only records from the last N minutes"),
    limit: int = Query(default=300, ge=1, le=5000),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ensure_machine_access(machine_id, user, db)
    q = db.query(FeatureRecord).filter(FeatureRecord.machine_id == machine_id)
    if minutes is not None:
        q = q.filter(FeatureRecord.window_end >= _now() - timedelta(minutes=minutes))
    rows = q.order_by(FeatureRecord.window_end.desc()).limit(limit).all()
    return [_record_dict(r) for r in reversed(rows)]  # oldest first, ready for charts


@router.get("/machine/{machine_id}/latest")
def latest_vector(machine_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ensure_machine_access(machine_id, user, db)
    r = (
        db.query(FeatureRecord)
        .filter(FeatureRecord.machine_id == machine_id)
        .order_by(FeatureRecord.window_end.desc())
        .first()
    )
    if r is None:
        raise HTTPException(404, f"No telemetry received yet for '{machine_id}'.")
    return _record_dict(r)


class MachineConnectionStatus(BaseModel):
    machine_id: str
    connection: str                 # NO_DEVICE | NEVER_CONNECTED | ONLINE | DATA_DELAYED | OFFLINE
    device_id: Optional[str] = None
    last_seen_at: Optional[datetime] = None
    seconds_since_last: Optional[float] = None
    mode: Optional[str] = None      # REAL | DEMO, from the newest record
    quality_status: Optional[str] = None
    sensor_quality: Optional[dict] = None
    missing_features: List[str] = []


@router.get("/machine/{machine_id}/status", response_model=MachineConnectionStatus)
def connection_status(machine_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ensure_machine_access(machine_id, user, db)
    return machine_connection(machine_id, db)


def machine_connection(machine_id: str, db: Session) -> dict:
    """Connection + sensor health for one machine (no access check: callers must do it)."""
    devices = db.query(Device).filter_by(machine_id=machine_id, active=True).all()
    if not devices:
        return {"machine_id": machine_id, "connection": "NO_DEVICE"}

    device = max(devices, key=lambda d: d.last_seen_at or datetime.min)
    if device.last_seen_at is None:
        return {"machine_id": machine_id, "connection": "NEVER_CONNECTED", "device_id": device.device_id}

    age = (_now() - device.last_seen_at).total_seconds()
    if age <= ONLINE_WITHIN_S:
        connection = "ONLINE"
    elif age <= DELAYED_WITHIN_S:
        connection = "DATA_DELAYED"
    else:
        connection = "OFFLINE"

    latest = (
        db.query(FeatureRecord)
        .filter(FeatureRecord.machine_id == machine_id)
        .order_by(FeatureRecord.window_end.desc())
        .first()
    )
    return {
        "machine_id": machine_id,
        "connection": connection,
        "device_id": device.device_id,
        "last_seen_at": device.last_seen_at,
        "seconds_since_last": round(age, 1),
        "mode": latest.mode if latest else None,
        "quality_status": latest.quality_status if latest else None,
        "sensor_quality": latest.sensor_quality if latest else None,
        "missing_features": latest.missing_features if latest else [],
    }


@router.get("/spec")
def feature_spec():
    """The 17-feature spec, so the dashboard and firmware can check they agree."""
    return {
        "feature_spec_version": FEATURE_SPEC_VERSION,
        "features": FEATURE_NAMES,
        "observation_period_s": OBSERVATION_PERIOD_S,
        # Labels, units and sensors, so the dashboard never hardcodes them.
        "definitions": [
            {"index": f.index, "name": f.name, "modality": f.modality, "label": f.label,
             "unit": f.unit, "domain": f.domain, "valid_min": f.valid_min, "valid_max": f.valid_max}
            for f in FEATURES
        ],
        "sensors": {m: s["sensor"] for m, s in SAMPLING.items()},
    }
