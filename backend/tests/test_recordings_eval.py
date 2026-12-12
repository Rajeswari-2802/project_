"""
Tests for labelled recordings, dataset export and the Table I evaluation tooling.
Run from the backend folder:   python -m pytest -q
"""

from datetime import datetime, timedelta, timezone

import pandas as pd
import pytest
from fastapi.testclient import TestClient

import security.passwords as passwords
passwords.ITERATIONS = 1_000

from main import app
from database.connection import SessionLocal
from models.company import Company
from models.device import Device
from models.machine import Machine
from models.user import OPERATOR, TECHNICIAN, User
from security.device_keys import hash_device_key
from services.features.feature_spec import FEATURE_NAMES

KEY = "rec-test-key"
PASSWORD = "TestPass@123"


@pytest.fixture(scope="module")
def client():
    db = SessionLocal()
    if not db.query(Company).filter_by(name="Rec Co").first():
        co, other = Company(name="Rec Co"), Company(name="Rec Other")
        db.add_all([co, other])
        db.flush()
        db.add_all([Machine(machine_id="REC-M1", machine_type="Rig", company_id=co.id),
                    Machine(machine_id="REC-OTHER", machine_type="Rig", company_id=other.id)])
        db.flush()
        db.add(Device(device_id="REC-DEV", machine_id="REC-M1", key_hash=hash_device_key(KEY)))
        db.add(User(name="Tech", email="tech@rec.test", role=TECHNICIAN, company_id=co.id,
                    password_hash=passwords.hash_password(PASSWORD)))
        db.add(User(name="Op", email="op@rec.test", role=OPERATOR, company_id=co.id,
                    password_hash=passwords.hash_password(PASSWORD)))
        db.commit()
    db.close()
    return TestClient(app)


def login(client, email):
    r = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def send_window(client, seq, mode="REAL"):
    now = datetime.now(timezone.utc)
    body = {"schema_version": "1.0", "device_id": "REC-DEV", "machine_id": "REC-M1", "seq": seq,
            "window_start": (now - timedelta(seconds=2)).isoformat(), "window_end": now.isoformat(),
            "mode": mode, "features": {n: 1.0 for n in FEATURE_NAMES}}
    body["features"]["temperature"] = 40.0
    assert client.post("/api/telemetry", json=body, headers={"X-Device-Key": KEY}).status_code == 201


def test_record_normal_then_fault_and_export(client, tmp_path):
    h = login(client, "tech@rec.test")
    r = client.post("/api/recordings/start", json={"machine_id": "REC-M1", "label": "normal"}, headers=h)
    assert r.status_code == 201 and r.json()["label"] == "NORMAL"
    rec_id = r.json()["recording_id"]
    assert client.post("/api/recordings/start", json={"machine_id": "REC-M1", "label": "NORMAL"},
                       headers=h).status_code == 409                      # one at a time per machine
    for i in range(5):
        send_window(client, i)
    stopped = client.post(f"/api/recordings/{rec_id}/stop", headers=h).json()
    assert stopped["windows"] == 5 and stopped["real_windows"] == 5

    r = client.post("/api/recordings/start", json={"machine_id": "REC-M1", "label": "IMBALANCE",
                                                    "severity": "5 g on blade"}, headers=h)
    for i in range(5, 9):
        send_window(client, i)
    client.post(f"/api/recordings/{r.json()['recording_id']}/stop", headers=h)

    from ml.datasets.export_recordings import export
    out = tmp_path / "rec.csv"
    export(out, include_demo=False)
    df = pd.read_csv(out)
    mine = df[df["machine_id"] == "REC-M1"]
    assert set(mine["role"]) == {"COMMISSIONING", "TEST"}
    assert (mine[mine["label"] == "IMBALANCE"]["fault_active"] == 1).all()


def test_operator_cannot_record(client):
    r = client.post("/api/recordings/start", json={"machine_id": "REC-M1", "label": "NORMAL"},
                    headers=login(client, "op@rec.test"))
    assert r.status_code == 403


def test_bad_label_and_other_company(client):
    h = login(client, "tech@rec.test")
    assert client.post("/api/recordings/start", json={"machine_id": "REC-M1", "label": "BROKEN"},
                       headers=h).status_code == 400
    assert client.post("/api/recordings/start", json={"machine_id": "REC-OTHER", "label": "NORMAL"},
                       headers=h).status_code == 404


def test_evaluation_pipeline_on_small_synthetic_set(tmp_path):
    from ml.datasets.make_synthetic_runs import generate
    from ml.datasets.schema import dataset_mode, load_dataset
    from ml.evaluation import methods, metrics
    from ml.evaluation.replay import replay_framework

    path = tmp_path / "syn.csv"
    generate(machines=1, seed=7, out=path)
    df = load_dataset(str(path))
    assert dataset_mode(df) == "DEMO"
    assert df[df["role"] == "TEST"]["run_id"].nunique() == 7

    for fn in (methods.fixed_threshold, methods.machine_baseline):
        m = metrics.compute(df, fn(df))
        assert 0.0 <= m["f1"] <= 1.0
    framework = metrics.compute(df, replay_framework(df))
    assert framework["detection_rate"] >= 0.8          # finds most synthetic faults
    assert framework["precision"] >= 0.9               # and rarely alarms on normal data

    from models.feature_record import FeatureRecord
    db = SessionLocal()
    assert db.query(FeatureRecord).filter(FeatureRecord.machine_id.like("EV%:%")).count() == 0  # cleaned up
    db.close()
