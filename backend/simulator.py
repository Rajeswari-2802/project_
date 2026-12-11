"""
SUMA-TEX V2 — Live Data Simulator

Generates realistic sensor readings for demo machines, runs the ML
pipeline and stores results. Use this until the ESP32-S3 is connected.

Run:  python simulator.py
Stop: Ctrl + C
"""

import random
import time
from datetime import datetime, timezone

from database.connection import SessionLocal
from database.tables import create_all_tables
from models.sensor_data import SensorData
from models.prediction import Prediction
from models.alert import Alert
from ml.inference.predict import predict as ml_predict


# Machines and their simulated health profile
MACHINES = {
    "LOOM-001": "HEALTHY",
    "LOOM-002": "HEALTHY",
    "LOOM-003": "BEARING",
    "LOOM-004": "ELECTRICAL",
}

SENSORS = {
    "LOOM-001": ["VIB-LOOM-001", "ACU-LOOM-001", "TMP-LOOM-001", "CUR-LOOM-001"],
    "LOOM-002": ["VIB-LOOM-002", "ACU-LOOM-002", "TMP-LOOM-002", "CUR-LOOM-002"],
    "LOOM-003": ["VIB-LOOM-003", "ACU-LOOM-003", "TMP-LOOM-003", "CUR-LOOM-003"],
    "LOOM-004": ["VIB-LOOM-004", "ACU-LOOM-004", "TMP-LOOM-004", "CUR-LOOM-004"],
}

INTERVAL_SECONDS = 5


def rng(base, spread):
    return round(random.gauss(base, spread), 4)


def healthy_features():
    return {
        "vibration_rms": rng(1.8, 0.15),
        "vibration_peak": rng(4.5, 0.4),
        "crest_factor": rng(2.5, 0.15),
        "dominant_frequency": rng(48.0, 1.5),
        "vibration_spectral_energy": rng(0.9, 0.08),
        "amp_1x_rpm": rng(0.30, 0.04),
        "amp_2x_rpm": rng(0.12, 0.02),
        "amp_05x_rpm": rng(0.05, 0.01),
        "amp_bpfo": rng(0.08, 0.02),
        "acoustic_rms": rng(0.32, 0.03),
        "zcr": rng(0.18, 0.02),
        "mfcc_1": rng(-12.4, 0.8),
        "mfcc_2": rng(8.1, 0.6),
        "acoustic_spectral_energy": rng(0.41, 0.04),
        "temperature": rng(48.0, 0.8),
        "temperature_trend": rng(0.0, 0.02),
        "temperature_rate": rng(0.0, 0.01),
        "current_rms": rng(4.3, 0.15),
        "current_peak": rng(6.1, 0.3),
        "current_variation": rng(0.15, 0.02),
        "current_thd": rng(3.2, 0.3),
        "rpm_normalized": rng(1.0, 0.02),
        "load_normalized": rng(0.65, 0.05),
        "runtime_hours": 1000,
    }


def bearing_features():
    f = healthy_features()
    f.update({
        "vibration_rms": rng(3.8, 0.4),
        "vibration_peak": rng(10.5, 1.2),
        "crest_factor": rng(4.6, 0.3),
        "dominant_frequency": rng(51.5, 2.0),
        "vibration_spectral_energy": rng(1.8, 0.2),
        "amp_bpfo": rng(1.20, 0.15),
        "acoustic_rms": rng(0.68, 0.06),
        "zcr": rng(0.32, 0.03),
        "temperature": rng(52.0, 1.2),
        "current_rms": rng(4.6, 0.20),
    })
    return f


def electrical_features():
    f = healthy_features()
    f.update({
        "current_rms": rng(6.2, 0.40),
        "current_peak": rng(11.5, 1.0),
        "current_variation": rng(0.48, 0.06),
        "current_thd": rng(8.5, 0.8),
        "temperature": rng(53.0, 1.2),
        "vibration_rms": rng(2.1, 0.25),
    })
    return f


PROFILES = {
    "HEALTHY": healthy_features,
    "BEARING": bearing_features,
    "ELECTRICAL": electrical_features,
}


def make_sensor_values(profile: str):
    """Return 4 sensor payloads for the given machine profile."""
    f = PROFILES[profile]()

    vib = {"x": f["vibration_rms"], "y": round(f["vibration_rms"] * 0.9, 4), "z": round(f["vibration_rms"] * 1.3, 4)}
    acu = {"value": f["acoustic_rms"]}
    tmp = {"temperature": f["temperature"]}
    cur = {"current": f["current_rms"]}

    return vib, acu, tmp, cur, f


def store_readings(db, machine_id, sensor_ids, values_tuple):
    vib, acu, tmp, cur, _ = values_tuple
    now = datetime.now(timezone.utc)

    for sid, values in zip(sensor_ids, [vib, acu, tmp, cur]):
        db.add(SensorData(
            sensor_id=sid,
            machine_id=machine_id,
            timestamp=now,
            values=values,
        ))


def maybe_create_alert(db, machine_id, condition, health_score, fault_probs):
    if condition not in ("WARNING", "CRITICAL"):
        return

    # Avoid spamming — only alert if no active alert for this machine
    existing = (
        db.query(Alert)
        .filter(Alert.machine_id == machine_id)
        .filter(Alert.status != "RESOLVED")
        .first()
    )
    if existing:
        return

    top = max(fault_probs, key=fault_probs.get) if fault_probs else "UNKNOWN"
    severity = "HIGH" if condition == "WARNING" else "CRITICAL"

    db.add(Alert(
        machine_id=machine_id,
        severity=severity,
        condition=condition,
        title=f"{top.capitalize()} anomaly detected on {machine_id}",
        message=(
            f"Two-stage ML pipeline flagged {machine_id} as {condition}. "
            f"Health score: {health_score}. Top evidence: {top}."
        ),
        evidence=fault_probs or {},
        recommended_action=(
            "Inspect bearing and coupling alignment." if top == "BEARING"
            else "Inspect electrical connections and current load."
            if top == "ELECTRICAL"
            else "Schedule maintenance inspection."
        ),
    ))


def run_once(db):
    for machine_id, profile in MACHINES.items():
        sensor_ids = SENSORS[machine_id]

        readings = make_sensor_values(profile)
        features = readings[4]

        # Store raw sensor data
        store_readings(db, machine_id, sensor_ids, readings)

        # Run ML
        result = ml_predict(features)

        # Store prediction
        db.add(Prediction(
            machine_id=machine_id,
            timestamp=datetime.now(timezone.utc),
            operating_state="STEADY_RUN",
            anomaly_score=result["anomaly_score"],
            condition=result["condition"],
            severity="LOW" if result["condition"] == "HEALTHY" else "MEDIUM",
            health_score=result["health_score"],
            prob_healthy=result["fault_probabilities"].get("HEALTHY"),
            prob_bearing=result["fault_probabilities"].get("BEARING"),
            prob_misalignment=result["fault_probabilities"].get("MISALIGNMENT"),
            prob_imbalance=result["fault_probabilities"].get("IMBALANCE"),
            prob_loosening=result["fault_probabilities"].get("LOOSENING"),
            prob_electrical=result["fault_probabilities"].get("ELECTRICAL"),
        ))

        # Maybe create alert
        maybe_create_alert(db, machine_id, result["condition"], result["health_score"], result["fault_probabilities"])

        print(f"  {machine_id:10s}  →  {result['condition']:9s}  health={result['health_score']:5.1f}  top={result['top_fault']}")

    db.commit()


def main():
    create_all_tables()
    db = SessionLocal()

    print("SUMA-TEX V2 — Live Simulator")
    print(f"Updating every {INTERVAL_SECONDS}s.  Press Ctrl+C to stop.\n")

    try:
        tick = 0
        while True:
            tick += 1
            print(f"[tick {tick}]  {datetime.now().strftime('%H:%M:%S')}")
            run_once(db)
            print()
            time.sleep(INTERVAL_SECONDS)
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        db.close()


if __name__ == "__main__":
    main()