"""
Seed the database with demo machines and sensors.
Run once:  python seed.py
"""

from database.connection import SessionLocal
from database.tables import create_all_tables
from models.machine import Machine
from models.sensor import Sensor
from models.alert import Alert


MACHINES = [
    {"machine_id": "LOOM-001", "machine_type": "Power Loom", "manufacturer": "XYZ", "model": "ABC-100", "rated_rpm": 1200, "motor_rating_kw": 5, "location": "Line A"},
    {"machine_id": "LOOM-002", "machine_type": "Power Loom", "manufacturer": "XYZ", "model": "ABC-100", "rated_rpm": 1200, "motor_rating_kw": 5, "location": "Line A"},
    {"machine_id": "LOOM-003", "machine_type": "Power Loom", "manufacturer": "XYZ", "model": "ABC-100", "rated_rpm": 1200, "motor_rating_kw": 5, "location": "Line B"},
    {"machine_id": "LOOM-004", "machine_type": "Power Loom", "manufacturer": "XYZ", "model": "ABC-100", "rated_rpm": 1200, "motor_rating_kw": 5, "location": "Line B"},
]

SENSOR_TYPES = [
    ("VIB", "vibration",   "Bearing", 1000),
    ("ACU", "acoustic",    "Motor",   16000),
    ("TMP", "temperature", "Bearing", 1),
    ("CUR", "current",     "Motor",   1000),
]


def seed():
    create_all_tables()
    db = SessionLocal()

    try:
        # Machines
        for m in MACHINES:
            if not db.query(Machine).filter_by(machine_id=m["machine_id"]).first():
                db.add(Machine(**m))
        db.commit()

        # Sensors — 4 per machine
        for m in MACHINES:
            for code, stype, loc, rate in SENSOR_TYPES:
                sid = f"{code}-{m['machine_id']}"
                if not db.query(Sensor).filter_by(sensor_id=sid).first():
                    db.add(Sensor(
                        sensor_id=sid,
                        machine_id=m["machine_id"],
                        sensor_type=stype,
                        location=loc,
                        sampling_rate_hz=rate,
                        calibration_status="CALIBRATED",
                    ))
        db.commit()

        # One demo alert
        if not db.query(Alert).first():
            db.add(Alert(
                machine_id="LOOM-003",
                severity="HIGH",
                condition="WARNING",
                title="Elevated vibration deviation",
                message="Vibration RMS deviated from machine baseline.",
                evidence={"vibration": "high", "current": "normal"},
                recommended_action="Inspect bearing and coupling alignment.",
            ))
            db.commit()

        print("Seed complete.")
        print(f"  Machines: {db.query(Machine).count()}")
        print(f"  Sensors:  {db.query(Sensor).count()}")
        print(f"  Alerts:   {db.query(Alert).count()}")
    finally:
        db.close()


if __name__ == "__main__":
    seed()