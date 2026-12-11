from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database.connection import get_db
from models.sensor_data import SensorData


router = APIRouter(prefix="/api/data", tags=["Sensor Data"])


# ---------- Schemas ----------

class SensorDataPoint(BaseModel):
    sensor_id: str = Field(..., min_length=1, max_length=50)
    machine_id: str = Field(..., min_length=1, max_length=50)
    timestamp: Optional[datetime] = None
    values: Dict[str, Any]


class BatchSensorData(BaseModel):
    machine_id: str = Field(..., min_length=1, max_length=50)
    timestamp: Optional[datetime] = None
    samples: List[SensorDataPoint] = Field(..., min_length=1)


class SensorDataResponse(BaseModel):
    sensor_id: str
    machine_id: str
    timestamp: datetime
    values: Dict[str, Any]

    class Config:
        from_attributes = True


class BatchSensorDataResponse(BaseModel):
    machine_id: str
    timestamp: datetime
    sample_count: int
    samples: List[SensorDataResponse]


# ---------- Helpers ----------

def _normalize_ts(ts: Optional[datetime]) -> datetime:
    if ts is None:
        return datetime.now(timezone.utc)
    if ts.tzinfo is None:
        return ts.replace(tzinfo=timezone.utc)
    return ts.astimezone(timezone.utc)


# ---------- Endpoints ----------

@router.post("/ingest", response_model=SensorDataResponse, status_code=201)
def ingest(data: SensorDataPoint, db: Session = Depends(get_db)):
    if not data.values:
        raise HTTPException(400, "Sensor values cannot be empty.")

    record = SensorData(
        sensor_id=data.sensor_id,
        machine_id=data.machine_id,
        timestamp=_normalize_ts(data.timestamp),
        values=data.values,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.post("/ingest/batch", response_model=BatchSensorDataResponse, status_code=201)
def ingest_batch(data: BatchSensorData, db: Session = Depends(get_db)):
    batch_ts = _normalize_ts(data.timestamp)
    stored: List[SensorData] = []

    for sample in data.samples:
        if sample.machine_id != data.machine_id:
            raise HTTPException(400, f"Machine ID mismatch for sensor '{sample.sensor_id}'.")
        if not sample.values:
            raise HTTPException(400, f"Empty values for sensor '{sample.sensor_id}'.")

        record = SensorData(
            sensor_id=sample.sensor_id,
            machine_id=sample.machine_id,
            timestamp=_normalize_ts(sample.timestamp),
            values=sample.values,
        )
        db.add(record)
        stored.append(record)

    db.commit()
    for r in stored:
        db.refresh(r)

    return {
        "machine_id": data.machine_id,
        "timestamp": batch_ts,
        "sample_count": len(stored),
        "samples": stored,
    }


@router.get("", response_model=List[SensorDataResponse])
def get_data(
    machine_id: Optional[str] = Query(default=None),
    sensor_id: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=5000),
    db: Session = Depends(get_db),
):
    q = db.query(SensorData)
    if machine_id:
        q = q.filter(SensorData.machine_id == machine_id)
    if sensor_id:
        q = q.filter(SensorData.sensor_id == sensor_id)
    return q.order_by(SensorData.timestamp.desc()).limit(limit).all()


@router.get("/machine/{machine_id}", response_model=List[SensorDataResponse])
def get_machine_data(
    machine_id: str,
    limit: int = Query(default=100, ge=1, le=5000),
    db: Session = Depends(get_db),
):
    return (
        db.query(SensorData)
        .filter(SensorData.machine_id == machine_id)
        .order_by(SensorData.timestamp.desc())
        .limit(limit)
        .all()
    )


@router.get("/sensor/{sensor_id}", response_model=List[SensorDataResponse])
def get_sensor_history(
    sensor_id: str,
    limit: int = Query(default=100, ge=1, le=5000),
    db: Session = Depends(get_db),
):
    return (
        db.query(SensorData)
        .filter(SensorData.sensor_id == sensor_id)
        .order_by(SensorData.timestamp.desc())
        .limit(limit)
        .all()
    )


@router.get("/machine/{machine_id}/latest", response_model=List[SensorDataResponse])
def get_latest(machine_id: str, db: Session = Depends(get_db)):
    rows = (
        db.query(SensorData)
        .filter(SensorData.machine_id == machine_id)
        .order_by(SensorData.timestamp.desc())
        .all()
    )
    latest: dict[str, SensorData] = {}
    for r in rows:
        if r.sensor_id not in latest:
            latest[r.sensor_id] = r
    return sorted(latest.values(), key=lambda r: r.timestamp, reverse=True)


@router.get("/count")
def count_data(
    machine_id: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    q = db.query(SensorData)
    if machine_id:
        q = q.filter(SensorData.machine_id == machine_id)
    return {"count": q.count()}