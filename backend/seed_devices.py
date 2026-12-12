"""
Register one DEMO ESP32 device per machine and save the keys for the simulator.

    python seed_devices.py

Creates devices ESP32-LOOM-001 ... and writes their keys to device_keys.json
(next to this file). That file is a secret: it is listed in .gitignore and
must never be committed. For a real ESP32, copy its key into the firmware config.

Safe to run again: existing devices are kept. If a device exists but its key
is not in device_keys.json (keys cannot be recovered), a new key is issued.
"""

import json
from pathlib import Path

from database.connection import SessionLocal
from database.tables import create_all_tables
from models.device import Device
from models.machine import Machine
from security.device_keys import hash_device_key, new_device_key

KEY_FILE = Path(__file__).with_name("device_keys.json")


def device_id_for(machine_id: str) -> str:
    return f"ESP32-{machine_id}"


def seed_devices() -> None:
    create_all_tables()
    keys = json.loads(KEY_FILE.read_text()) if KEY_FILE.exists() else {}

    db = SessionLocal()
    try:
        for m in db.query(Machine).filter_by(active=True).order_by(Machine.machine_id).all():
            device_id = device_id_for(m.machine_id)
            d = db.query(Device).filter_by(device_id=device_id).first()

            if d is None:
                key = new_device_key()
                db.add(Device(device_id=device_id, machine_id=m.machine_id, key_hash=hash_device_key(key)))
                keys[device_id] = {"machine_id": m.machine_id, "key": key}
                print(f"  + device  {device_id:<20} -> {m.machine_id}")
            elif device_id not in keys:
                key = new_device_key()
                d.key_hash = hash_device_key(key)
                keys[device_id] = {"machine_id": m.machine_id, "key": key}
                print(f"  ~ new key {device_id:<20} (old key was not saved)")
            else:
                print(f"  = exists  {device_id:<20} -> {m.machine_id}")
        db.commit()
    finally:
        db.close()

    KEY_FILE.write_text(json.dumps(keys, indent=2))
    print(f"\nKeys saved to {KEY_FILE.name} (secret, not committed to Git).")


if __name__ == "__main__":
    seed_devices()
