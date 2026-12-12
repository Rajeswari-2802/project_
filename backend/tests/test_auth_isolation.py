"""
Tests for login, roles and company data isolation.

Run from the backend folder:
    python -m pytest -q

They use a temporary database file, so your real sumatex.db is never touched.
"""

import os
import tempfile

# Point the app at a throwaway database BEFORE importing anything from the backend.
_TMP_DIR = tempfile.mkdtemp(prefix="sumatex_test_")
os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(_TMP_DIR, "test.db").replace("\\", "/")

import pytest
from fastapi.testclient import TestClient

import security.passwords as passwords
passwords.ITERATIONS = 1_000  # fast hashing for tests only (real logins use 600,000)

from main import app
from database.connection import SessionLocal
from models.alert import Alert
from models.company import Company
from models.machine import Machine
from models.user import COMPANY_ADMIN, OPERATOR, SUPER_ADMIN, User

PASSWORD = "TestPass@123"


@pytest.fixture(scope="module")
def client():
    db = SessionLocal()
    abc = Company(name="ABC Test")
    xyz = Company(name="XYZ Test")
    db.add_all([abc, xyz])
    db.flush()
    db.add_all([
        Machine(machine_id="T-ABC-1", machine_type="Power Loom", company_id=abc.id),
        Machine(machine_id="T-XYZ-1", machine_type="Power Loom", company_id=xyz.id),
    ])
    db.flush()
    db.add_all([
        Alert(machine_id="T-ABC-1", severity="HIGH", condition="WARNING", title="abc alert", message="test", status="NEW"),
        Alert(machine_id="T-XYZ-1", severity="HIGH", condition="WARNING", title="xyz alert", message="test", status="NEW"),
    ])
    for email, role, company in [
        ("super@test.local", SUPER_ADMIN, None),
        ("admin@abc.test", COMPANY_ADMIN, abc.id),
        ("operator@abc.test", OPERATOR, abc.id),
        ("admin@xyz.test", COMPANY_ADMIN, xyz.id),
    ]:
        db.add(User(name=email, email=email, role=role, company_id=company,
                    password_hash=passwords.hash_password(PASSWORD)))
    db.commit()
    db.close()
    return TestClient(app)


def login(client, email):
    r = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def machine_ids(client, headers):
    return sorted(m["machine_id"] for m in client.get("/api/machines", headers=headers).json())


# ---------------- login ----------------

def test_no_token_is_rejected(client):
    assert client.get("/api/machines").status_code == 401


def test_wrong_password_is_rejected(client):
    r = client.post("/api/auth/login", json={"email": "admin@abc.test", "password": "wrong-password"})
    assert r.status_code == 401


def test_tampered_token_is_rejected(client):
    headers = login(client, "admin@abc.test")
    bad = {"Authorization": headers["Authorization"][:-3] + "abc"}
    assert client.get("/api/machines", headers=bad).status_code == 401


def test_me_returns_company(client):
    me = client.get("/api/auth/me", headers=login(client, "operator@abc.test")).json()
    assert me["role"] == OPERATOR and me["company_name"] == "ABC Test"


# ---------------- company isolation ----------------

def test_each_company_sees_only_its_machines(client):
    assert machine_ids(client, login(client, "operator@abc.test")) == ["T-ABC-1"]
    assert machine_ids(client, login(client, "admin@xyz.test")) == ["T-XYZ-1"]


def test_super_admin_sees_everything(client):
    ids = machine_ids(client, login(client, "super@test.local"))
    assert "T-ABC-1" in ids and "T-XYZ-1" in ids


def test_other_company_machine_looks_like_not_found(client):
    h = login(client, "operator@abc.test")
    assert client.get("/api/machines/T-XYZ-1", headers=h).status_code == 404
    assert client.get("/api/alerts/machine/T-XYZ-1", headers=h).status_code == 404
    assert client.get("/api/predictions/machine/T-XYZ-1", headers=h).status_code == 404


def test_alert_list_is_filtered_by_company(client):
    titles = [a["title"] for a in client.get("/api/alerts", headers=login(client, "operator@abc.test")).json()]
    assert titles == ["abc alert"]


def test_cannot_change_other_company_alert(client):
    h = login(client, "admin@abc.test")
    xyz_alert = [a for a in client.get("/api/alerts", headers=login(client, "admin@xyz.test")).json()][0]
    r = client.patch(f"/api/alerts/{xyz_alert['alert_id']}", json={"status": "RESOLVED"}, headers=h)
    assert r.status_code == 404


# ---------------- roles ----------------

def test_operator_cannot_create_machine(client):
    r = client.post("/api/machines", json={"machine_id": "X-1", "machine_type": "Loom"},
                    headers=login(client, "operator@abc.test"))
    assert r.status_code == 403


def test_company_admin_creates_machine_in_own_company_only(client):
    r = client.post("/api/machines",
                    json={"machine_id": "T-ABC-2", "machine_type": "Loom", "company_id": 999},
                    headers=login(client, "admin@abc.test"))
    assert r.status_code == 201
    abc_id = client.get("/api/auth/me", headers=login(client, "admin@abc.test")).json()["company_id"]
    assert r.json()["company_id"] == abc_id  # the company_id sent by the client was ignored


def test_operator_can_acknowledge_but_not_resolve(client):
    h = login(client, "operator@abc.test")
    alert_id = client.get("/api/alerts", headers=h).json()[0]["alert_id"]
    assert client.patch(f"/api/alerts/{alert_id}", json={"status": "RESOLVED"}, headers=h).status_code == 403
    assert client.patch(f"/api/alerts/{alert_id}", json={"status": "ACKNOWLEDGED"}, headers=h).status_code == 200


def test_company_admin_cannot_create_super_admin(client):
    r = client.post("/api/users",
                    json={"name": "Sneaky", "email": "sneaky@abc.test", "password": "Password@1",
                          "role": "SUPER_ADMIN"},
                    headers=login(client, "admin@abc.test"))
    assert r.status_code == 403


def test_company_admin_sees_only_own_users(client):
    emails = [u["email"] for u in client.get("/api/users", headers=login(client, "admin@abc.test")).json()]
    assert "admin@xyz.test" not in emails and "operator@abc.test" in emails
