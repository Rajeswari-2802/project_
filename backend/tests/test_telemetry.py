"""
Tests for the ESP32 telemetry endpoint (payload v1).

Run from the backend folder:
    python -m pytest -q
"""

# The throwaway test database is set up in tests/conftest.py.

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

import security.passwords as passwords
passwords.ITERATIONS = 1_000

from main import app
from database.connection import SessionLocal
from models.company import Company
from models.device import Device
from models.machine import Machine
from models.user import COMPANY_ADMIN, User
from security.device_keys import hash_device_key
from services.features.feature_spec import FEATURE_NAMES

KEY = "test-device-key-123"
PASSWORD = "TestPass@123"


@pytest.fixture(scope="module")
def client():
    db = SessionLocal()
    if not db.query(Device).filter_by(device_id="TEL-DEV-1").first():
        a = Company(name="Telemetry Co A")
        b = Company(name="Telemetry Co B")
        db.add_all([a, b])
        db.flush()
        db.add_all([
            Machine(machine_id="TEL-M-1", machine_type="Loom", company_id=a.id),
            Machine(machine_id="TEL-M-2", machine_type="Loom", company_id=b.id),
        ])
        db.flush()
        db.add(Device(device_id="TEL-DEV-1", machine_id="TEL-M-1", key_hash=hash_device_key(KEY)))
        db.add(User(name="A admin", email="tel-admin@a.test", role=COMPANY_ADMIN, company_id=a.id,
                    password_hash=passwords.hash_password(PASSWORD)))
        db.add(User(name="B admin", email="tel-admin@b.test", role=COMPANY_ADMIN, company_id=b.id,
                    password_hash=passwords.hash_password(PASSWORD)))
        db.commit()
    db.close()
    return TestClient(app)


_seq = iter(range(10_000))


def payload(**overrides):
    now = datetime.now(timezone.utc)
    body = {
        "schema_version": "1.0",
        "device_id": "TEL-DEV-1",
        "machine_id": "TEL-M-1",
        "seq": next(_seq),
        "window_start": (now - timedelta(seconds=2)).isoformat(),
        "window_end": now.isoformat(),
        "mode": "DEMO",
        "features": {name: 1.0 for name in FEATURE_NAMES},
        "quality": {"vibration": "OK", "acoustic": "OK", "temperature": "OK", "current": "OK"},
    }
    body["features"]["temperature"] = 40.0
    body.update(overrides)
    return body


def send(client, body, key=KEY):
    return client.post("/api/telemetry", json=body, headers={"X-Device-Key": key})


def login(client, email):
    r = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


# ---------------- device authentication ----------------

def test_valid_message_is_stored(client):
    r = send(client, payload())
    assert r.status_code == 201, r.text
    assert r.json()["status"] == "stored" and r.json()["quality_status"] == "OK"


def test_wrong_key_rejected(client):
    assert send(client, payload(), key="wrong").status_code == 401


def test_missing_key_rejected(client):
    assert client.post("/api/telemetry", json=payload()).status_code == 401


def test_device_cannot_report_for_another_machine(client):
    assert send(client, payload(machine_id="TEL-M-2")).status_code == 403


# ---------------- duplicates ----------------

def test_retry_is_stored_once(client):
    body = payload()
    assert send(client, body).status_code == 201
    second = send(client, body)
    assert second.status_code == 200 and second.json()["status"] == "duplicate"


# ---------------- data quality: never zero-fill ----------------

def test_missing_feature_stays_null(client):
    body = payload()
    del body["features"]["mfcc_3"]
    r = send(client, body)
    assert r.json()["quality_status"] == "PARTIAL"
    assert r.json()["missing_features"] == ["mfcc_3"]
    latest = client.get("/api/telemetry/machine/TEL-M-1/latest", headers=login(client, "tel-admin@a.test")).json()
    assert latest["features"]["mfcc_3"] is None      # NOT 0.0


def test_out_of_range_value_is_flagged(client):
    body = payload()
    body["features"]["temperature"] = 400.0          # DS18B20 cannot read 400 °C
    r = send(client, body)
    assert r.json()["invalid_features"][0]["name"] == "temperature"
    assert r.json()["invalid_features"][0]["reason"] == "out_of_range"


def test_disconnected_sensor_nulls_its_features(client):
    body = payload(quality={"temperature": "DISCONNECTED"})
    r = send(client, body)
    assert r.json()["quality_status"] == "SENSOR_ERROR"
    assert set(r.json()["missing_features"]) == {"temperature", "temperature_rate"}


def test_unknown_feature_name_rejected(client):
    body = payload()
    body["features"]["vib_rms_typo"] = 1.0
    assert send(client, body).status_code == 422


def test_future_timestamp_rejected(client):
    future = datetime.now(timezone.utc) + timedelta(hours=2)
    body = payload(window_start=future.isoformat(), window_end=(future + timedelta(seconds=2)).isoformat())
    assert send(client, body).status_code == 422


# ---------------- dashboard side ----------------

def test_status_shows_online_and_demo(client):
    send(client, payload())
    s = client.get("/api/telemetry/machine/TEL-M-1/status", headers=login(client, "tel-admin@a.test")).json()
    assert s["connection"] == "ONLINE" and s["mode"] == "DEMO"


def test_other_company_cannot_read_telemetry(client):
    h = login(client, "tel-admin@b.test")
    assert client.get("/api/telemetry/machine/TEL-M-1", headers=h).status_code == 404


def test_machine_without_device_reports_no_device(client):
    s = client.get("/api/telemetry/machine/TEL-M-2/status", headers=login(client, "tel-admin@b.test")).json()
    assert s["connection"] == "NO_DEVICE"


def test_admin_registers_device_and_key_works(client):
    h = login(client, "tel-admin@b.test")
    r = client.post("/api/devices", json={"device_id": "TEL-DEV-2", "machine_id": "TEL-M-2"}, headers=h)
    assert r.status_code == 201
    key = r.json()["device_key"]
    body = payload(device_id="TEL-DEV-2", machine_id="TEL-M-2")
    assert send(client, body, key=key).status_code == 201


def test_admin_cannot_register_device_on_other_company_machine(client):
    h = login(client, "tel-admin@b.test")
    r = client.post("/api/devices", json={"device_id": "TEL-DEV-X", "machine_id": "TEL-M-1"}, headers=h)
    assert r.status_code == 404


def test_spec_endpoint_serves_definitions(client):
    r = client.get("/api/telemetry/spec")
    assert r.status_code == 200
    body = r.json()
    assert body["features"] == FEATURE_NAMES
    assert [d["name"] for d in body["definitions"]] == FEATURE_NAMES
    assert body["definitions"][0]["unit"] == "g"
    assert body["sensors"]["acoustic"] == "MAX4466"
