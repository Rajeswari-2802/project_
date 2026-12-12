"""
Replay a labelled dataset through the REAL intelligence engine
(services/health/engine.py), not a copy of it, so the "full framework"
numbers in Table I always describe exactly what the deployed software does.

For each machine:
  1. the COMMISSIONING run is replayed so the engine learns that machine's
     baselines (one per operating state);
  2. every TEST run starts from a fresh copy of those learned baselines, so runs
     never influence each other (run-level evaluation, no leakage).

Everything is written under temporary machine IDs ("EV<tag>:...") and
deleted at the end, so a real database is never polluted.
"""

import copy
import math
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional

import pandas as pd

from database.connection import SessionLocal
from database.tables import create_all_tables
from models.alert import Alert
from models.assessment import ConditionAssessment
from models.baseline import BaselineVersion, MachineBaseline
from models.feature_record import FeatureRecord
from services.features.feature_spec import FEATURE_NAMES, FEATURE_SPEC_VERSION, MODALITIES
from services.health import config, engine
from services.preprocessing.validation import validate_feature_vector

POSITIVE = {"WARNING", "ABNORMAL", "CRITICAL"}
ASSESSED = POSITIVE | {"NORMAL"}


def _features(row) -> Dict[str, Optional[float]]:
    out = {}
    for f in FEATURE_NAMES:
        v = row[f]
        out[f] = None if v is None or (isinstance(v, float) and math.isnan(v)) else float(v)
    return out


def _replay_rows(db, key: str, rows: pd.DataFrame) -> List[str]:
    statuses = []
    t = datetime(2026, 1, 1)
    for i, row in enumerate(rows.itertuples(index=False)):
        r = row._asdict()
        checked = validate_feature_vector(_features(r))
        rec = FeatureRecord(
            machine_id=key, device_id=key, seq=i,
            window_start=t + timedelta(seconds=2 * i), window_end=t + timedelta(seconds=2 * (i + 1)),
            received_at=t, mode=r["mode"], schema_version="1.0", feature_spec_version=FEATURE_SPEC_VERSION,
            features=checked.features, sensor_quality=checked.sensor_quality,
            missing_features=checked.missing, invalid_features=checked.invalid,
            quality_status=checked.quality_status,
        )
        db.add(rec)
        db.flush()
        statuses.append(engine.assess(rec, db).status)
    db.commit()
    return statuses


def _copy_baselines(db, src: str, dst: str) -> None:
    for b in db.query(MachineBaseline).filter_by(machine_id=src).all():
        db.add(MachineBaseline(machine_id=dst, operating_state=b.operating_state, status=b.status,
                               version=b.version, samples=b.samples, adaptations=0,
                               stats=copy.deepcopy(b.stats)))
    db.commit()


def _cleanup(db, prefix: str) -> None:
    for model in (FeatureRecord, ConditionAssessment, MachineBaseline, BaselineVersion, Alert):
        db.query(model).filter(model.machine_id.like(prefix + "%")).delete(synchronize_session=False)
    db.commit()


def replay_framework(df: pd.DataFrame, scored_modalities: Optional[List[str]] = None) -> pd.DataFrame:
    """Return one row per TEST window: run_id, window_index, status, positive, assessed."""
    create_all_tables()
    saved = list(config.SCORED_MODALITIES)
    config.SCORED_MODALITIES = list(scored_modalities or MODALITIES)
    prefix = f"EV{uuid.uuid4().hex[:6]}:"
    db = SessionLocal()
    out = []
    try:
        for machine, mdf in df.groupby("machine_id", sort=True):
            base_key = prefix + machine
            _replay_rows(db, base_key, mdf[mdf["role"] == "COMMISSIONING"])
            for run_id, rdf in mdf[mdf["role"] == "TEST"].groupby("run_id", sort=True):
                key = prefix + run_id
                _copy_baselines(db, base_key, key)
                statuses = _replay_rows(db, key, rdf)
                for idx, st in zip(rdf["window_index"], statuses):
                    out.append({"run_id": run_id, "window_index": idx, "status": st,
                                "positive": st in POSITIVE, "assessed": st in ASSESSED})
    finally:
        config.SCORED_MODALITIES = saved
        db.rollback()
        _cleanup(db, prefix)
        db.close()
    return pd.DataFrame(out)
