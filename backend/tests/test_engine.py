"""
Tests for the intelligence layer (Paper 2), driven through the real
POST /api/telemetry endpoint so the whole pipeline is exercised.

Each scenario uses its own machine, so results never mix.
Run from the backend folder:   python -m pytest -q
"""

import random
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

import security.passwords as passwords
passwords.ITERATIONS = 1_000

from main import app
from database.connection import SessionLocal
from models.alert import Alert
from models.company import Company
from models.device import Device
from models.machine import Machine
from models.user import COMPANY_ADMIN, User
from security.device_keys import hash_device_key
from services.health import config
from services.health.health_indicator import decide_status, health_indicator
from services.health.operating_state import classify_state, is_stable

KEY = "engine-test-key"
PASSWORD = "TestPass@123"
MACHINES = ["ENG-NORMAL", "ENG-FAULT", "ENG-STATE", "ENG-SENSOR", "ENG-OTHER"]


@pytest.fixture(scope="module")
def client():
    config.MIN_BASELINE_SAMPLES = {"IDLE": 10, "RUN": 20, "HIGH_LOAD": 10}  # faster learning for tests
    db = SessionLocal()
    if not db.query(Company).filter_by(name="Engine Co").first():
        co = Company(name="Engine Co")
        other = Company(name="Engine Other Co")
        db.add_all([co, other])
        db.flush()
        for m in MACHINES:
            db.add(Machine(machine_id=m, machine_type="Loom", company_id=other.id if m == "ENG-OTHER" else co.id))
        db.flush()
        for m in MACHINES:
            db.add(Device(device_id=f"DEV-{m}", machine_id=m, key_hash=hash_device_key(KEY)))
        db.add(User(name="Eng admin", email="eng@co.test", role=COMPANY_ADMIN, company_id=co.id,
                    password_hash=passwords.hash_password(PASSWORD)))
        db.commit()
    db.close()
    return TestClient(app)


class Loom:
    """Sends synthetic windows for one test machine with increasing timestamps."""

    def __init__(self, client, machine_id, seed=1):
        self.client, self.machine_id = client, machine_id
        self.rng = random.Random(seed)
        self.seq = 0
        self.t = datetime.now(timezone.utc) - timedelta(hours=2)

    def features(self, load=1.0, fault=0.0, electrical=0.0):
        r = self.rng.gauss
        v = (0.30 * load + 0.02) * (1 + 0.9 * fault) * r(1, 0.04)
        crest = r(3.2, 0.15) + 1.6 * fault
        a = (0.06 * load + 0.01) * (1 + 0.6 * fault) * r(1, 0.05)
        i = (3.8 * load + 0.3) * r(1, 0.02)
        iv = (0.10 * load + 0.02) * (1 + 3 * electrical)
        return {
            "vibration_rms": v, "vibration_peak": v * crest, "crest_factor": crest,
            "vibration_kurtosis": r(3.1, 0.15) + 4 * fault, "dominant_frequency": r(24, 0.3),
            "vibration_spectral_energy": v * v * 256 * r(1, 0.05),
            "acoustic_rms": a, "zcr": r(0.12, 0.01) + 0.04 * fault, "mfcc_1": r(-220 + 25 * load, 4),
            "mfcc_2": r(48, 3) - 6 * fault, "mfcc_3": r(-10, 2) + 4 * fault,
            "acoustic_spectral_energy": a * a * 256 * r(1, 0.06),
            "temperature": 34 + 6 * load + 7 * fault + r(0, 0.15), "temperature_rate": r(0, 0.08) + 0.5 * fault,
            "current_rms": i, "current_peak": i * 1.414 * r(1, 0.02),
            "current_variation": abs(r(iv, iv * 0.1)),
        }

    def send(self, features, quality=None):
        start = self.t
        self.t += timedelta(seconds=2)
        body = {
            "schema_version": "1.0", "device_id": f"DEV-{self.machine_id}", "machine_id": self.machine_id,
            "seq": self.seq, "window_start": start.isoformat(), "window_end": self.t.isoformat(),
            "mode": "DEMO", "features": features, "quality": quality or {},
        }
        self.seq += 1
        r = self.client.post("/api/telemetry", json=body, headers={"X-Device-Key": KEY})
        assert r.status_code == 201, r.text
        return r.json()

    def run(self, n, **kw):
        return [self.send(self.features(**kw))["condition_status"] for _ in range(n)]


def headers(client):
    r = client.post("/api/auth/login", json={"email": "eng@co.test", "password": PASSWORD})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def engine_alerts(machine_id):
    db = SessionLocal()
    try:
        return [a for a in db.query(Alert).filter_by(machine_id=machine_id).all()
                if isinstance(a.evidence, dict) and a.evidence.get("source") == "intelligence-engine"]
    finally:
        db.close()


# ---------------- pure functions ----------------

def test_operating_state_bands():
    assert classify_state(None) == "UNKNOWN"
    assert classify_state(0.05) == "OFF"
    assert classify_state(0.4) == "IDLE"
    assert classify_state(4.1) == "RUN"
    assert classify_state(5.4) == "HIGH_LOAD"
    assert is_stable("RUN", ["RUN", "RUN"]) and not is_stable("RUN", ["IDLE", "RUN"])


def test_health_indicator_mapping():
    assert health_indicator(1.0) == 100.0
    assert health_indicator(config.HEALTH_ZERO_AT) == 0.0
    assert health_indicator(None) is None


def test_single_spike_is_not_a_warning():
    assert decide_status(9.0, persistence=1, agreeing=["vibration", "acoustic"]) == "NORMAL"
    assert decide_status(3.2, persistence=3, agreeing=[]) == "WARNING"
    assert decide_status(9.0, persistence=5, agreeing=["vibration", "acoustic"]) == "CRITICAL"


# ---------------- full pipeline ----------------

def test_learning_then_normal_without_alerts(client):
    loom = Loom(client, "ENG-NORMAL", seed=11)
    first = loom.run(10)
    assert set(first) == {"INSUFFICIENT_DATA"}               # baseline still learning
    later = loom.run(60)[-30:]
    assert later.count("NORMAL") >= 28                        # normal data stays normal
    assert engine_alerts("ENG-NORMAL") == []


def test_one_window_spike_does_not_alert(client):
    loom = Loom(client, "ENG-NORMAL", seed=12)
    loom.seq, loom.t = 10_000, datetime.now(timezone.utc) - timedelta(minutes=30)
    loom.run(3)
    f = loom.features()
    f["vibration_rms"] *= 3
    assert loom.send(f)["condition_status"] == "NORMAL"
    assert engine_alerts("ENG-NORMAL") == []


def test_persistent_fault_raises_one_explained_alert_and_freezes_baseline(client):
    loom = Loom(client, "ENG-FAULT", seed=21)
    loom.run(40)
    h = headers(client)
    before = client.get("/api/health/machine/ENG-FAULT/baseline", headers=h).json()
    kurt_before = [s for s in before["states"] if s["operating_state"] == "RUN"][0]["means"]["vibration_kurtosis"]

    statuses = loom.run(10, fault=0.8)
    assert statuses[-1] in ("ABNORMAL", "CRITICAL")
    assert "WARNING" in statuses or "ABNORMAL" in statuses

    alerts = engine_alerts("ENG-FAULT")
    assert len(alerts) == 1                                    # escalated, not repeated
    latest = client.get("/api/health/machine/ENG-FAULT/latest", headers=h).json()
    assert latest["explanation"]["observed"]                   # measured deviations listed
    assert any("bearing" in c for c in latest["explanation"]["possible_causes"])
    assert "not a confirmed diagnosis" in latest["explanation"]["note"]
    assert latest["baseline_version"] == 1 and latest["engine_version"] == config.ENGINE_VERSION

    after = client.get("/api/health/machine/ENG-FAULT/baseline", headers=h).json()
    kurt_after = [s for s in after["states"] if s["operating_state"] == "RUN"][0]["means"]["vibration_kurtosis"]
    assert kurt_after == kurt_before                           # fault was not learned as normal


def test_high_load_is_not_compared_with_run_baseline(client):
    loom = Loom(client, "ENG-STATE", seed=31)
    loom.run(40)                                               # RUN baseline ready
    statuses = loom.run(8, load=1.35)                          # switch to high load
    assert "ABNORMAL" not in statuses and "CRITICAL" not in statuses
    assert statuses[-1] == "INSUFFICIENT_DATA"                 # learning the HIGH_LOAD baseline
    assert engine_alerts("ENG-STATE") == []


def test_sensor_disconnect_is_sensor_error_not_machine_fault(client):
    loom = Loom(client, "ENG-SENSOR", seed=41)
    loom.run(40)
    f = loom.features()
    f["temperature"] = f["temperature_rate"] = None
    r = loom.send(f, quality={"temperature": "DISCONNECTED"})
    assert r["condition_status"] == "SENSOR_ERROR"
    latest = client.get("/api/health/machine/ENG-SENSOR/latest", headers=headers(client)).json()
    assert latest["z_scores"]["temperature"] is None           # missing stays missing
    assert "not a machine fault" in latest["explanation"]["possible_causes"][0]


def test_overview_is_company_scoped(client):
    Loom(client, "ENG-OTHER", seed=51).run(3)
    ids = [m["machine_id"] for m in client.get("/api/health/overview", headers=headers(client)).json()["machines"]]
    assert "ENG-NORMAL" in ids and "ENG-OTHER" not in ids
    assert client.get("/api/health/machine/ENG-OTHER/latest", headers=headers(client)).status_code == 404


def test_baseline_reset_relearns(client):
    h = headers(client)
    r = client.post("/api/health/machine/ENG-STATE/baseline/reset", headers=h)
    assert r.status_code == 200 and r.json()["baselines_reset"] >= 1
    states = client.get("/api/health/machine/ENG-STATE/baseline", headers=h).json()["states"]
    assert all(s["status"] == "NOT_STARTED" for s in states)


def test_slow_drift_is_detected_not_learned_away(client):
    """A fault that grows by a tiny amount each window must still be caught (bounded adaptation)."""
    loom = Loom(client, "ENG-NORMAL", seed=61)
    loom.seq, loom.t = 20_000, datetime.now(timezone.utc) - timedelta(minutes=20)
    statuses = []
    for k in range(400):                        # fault grows from 0 to 1 over 400 windows
        statuses += loom.run(1, fault=k / 400)
    assert statuses[-1] in ("ABNORMAL", "CRITICAL")
    assert len(engine_alerts("ENG-NORMAL")) == 1


def test_engine_config_endpoint(client):
    from services.health import config
    assert client.get("/api/health/config").status_code == 401
    body = client.get("/api/health/config", headers=headers(client)).json()
    assert body["thresholds"]["warning"] == config.T_WARN
    assert body["thresholds"]["critical"] == config.T_CRITICAL
    assert body["persistence"] == {"window": config.PERSIST_WINDOW, "min_flagged": config.PERSIST_MIN}
