"""
Generate a SYNTHETIC labelled dataset (mode = DEMO) in the standard format.

    python -m ml.datasets.make_synthetic_runs
    python -m ml.datasets.make_synthetic_runs --machines 6 --seed 2026

Purpose: test the evaluation pipeline and the classifier code BEFORE enough
real recordings exist. The fault signatures follow the expected trends of
Paper 1, Table IV, but they are invented. Results computed on this file
show that the software works; they are NOT experimental results and must
never be reported as such.

What it contains, per machine:
  - machines differ from each other (vibration level, temperature, current, ...),
    which is the reason a machine-specific baseline is needed;
  - every run cycles IDLE -> RUN -> HIGH_LOAD, the reason for state-aware baselines;
  - 1 COMMISSIONING normal run, 2 TEST normal runs, and 1 TEST run per fault
    type, where the fault starts at window 90 and grows over 120 windows.
"""

import argparse
import csv
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

from ml.datasets.schema import COLUMNS
from services.features.feature_spec import FEATURE_NAMES

OUT = Path(__file__).with_name("synthetic_runs.csv")
FAULTS = ["IMBALANCE", "MISALIGNMENT", "LOOSENESS", "BEARING", "ELECTRICAL"]
RUN_WINDOWS = 300
COMMISSIONING_WINDOWS = 300
FAULT_ONSET = 90
FAULT_RAMP = 120
CYCLE = [("IDLE", 0.0, 10), ("RUN", 1.0, 65), ("HIGH_LOAD", 1.35, 15)]   # 90 windows = 3 min


def machine_profile(rng: random.Random) -> dict:
    """Each machine has its own 'normal' (different mounting, motor, age)."""
    return {
        "vib": rng.uniform(0.7, 1.4), "ac": rng.uniform(0.7, 1.4), "cur": rng.uniform(0.85, 1.15),
        "temp": rng.uniform(-4.0, 6.0), "freq": rng.uniform(22.5, 25.5), "kurt": rng.uniform(-0.2, 0.3),
    }


def load_at(i: int, phase: int) -> float:
    k = (i + phase) % sum(n for _, _, n in CYCLE)
    for _, load, n in CYCLE:
        if k < n:
            return load
        k -= n
    return 1.0


def normal_features(rng: random.Random, p: dict, load: float) -> dict:
    g = rng.gauss
    running = load > 0
    v = (0.30 * load + 0.02) * p["vib"] * g(1, 0.04)
    crest = g(3.2, 0.15)
    a = (0.06 * load + 0.01) * p["ac"] * g(1, 0.05)
    i = (3.8 * load + 0.3) * p["cur"] * g(1, 0.02)
    iv = 0.10 * load + 0.02
    return {
        "vibration_rms": v, "vibration_peak": v * crest, "crest_factor": crest,
        "vibration_kurtosis": g(3.1 + p["kurt"], 0.15) if running else g(3.0, 0.3),
        "dominant_frequency": g(p["freq"], 0.3) if running else g(50.0, 8.0),
        "vibration_spectral_energy": v * v * 256 * g(1, 0.05),
        "acoustic_rms": a, "zcr": g(0.12, 0.01),
        "mfcc_1": g(-220 + 25 * load, 4), "mfcc_2": g(48, 3), "mfcc_3": g(-10, 2),
        "acoustic_spectral_energy": a * a * 256 * g(1, 0.06),
        "temperature": 34 + 6 * load + p["temp"] + g(0, 0.15), "temperature_rate": g(0, 0.08),
        "current_rms": i, "current_peak": i * 1.414 * g(1, 0.02),
        "current_variation": abs(g(iv, iv * 0.1)),
    }


def apply_fault(f: dict, fault: str, s: float, running: bool, p: dict) -> None:
    """Change features in place for fault severity s (0..1). Synthetic signatures only."""
    if s <= 0 or not running:
        return
    if fault == "IMBALANCE":
        k = 1 + 1.2 * s
        f["vibration_rms"] *= k; f["vibration_peak"] *= k; f["vibration_spectral_energy"] *= k * k
        f["current_rms"] *= 1 + 0.04 * s
    elif fault == "MISALIGNMENT":
        k = 1 + 0.7 * s
        f["vibration_rms"] *= k; f["vibration_peak"] *= k; f["vibration_spectral_energy"] *= k * k
        if s > 0.5:
            f["dominant_frequency"] = 2 * p["freq"] + random.gauss(0, 0.3)
        f["temperature"] += 4 * s
        f["current_rms"] *= 1 + 0.05 * s
    elif fault == "LOOSENESS":
        f["crest_factor"] += 1.8 * s
        f["vibration_kurtosis"] += 2.5 * s
        f["vibration_rms"] *= 1 + 0.3 * s
        f["vibration_peak"] = f["vibration_rms"] * f["crest_factor"]
        f["acoustic_rms"] *= 1 + 0.5 * s; f["acoustic_spectral_energy"] *= (1 + 0.5 * s) ** 2
        f["zcr"] += 0.03 * s; f["mfcc_3"] += 3 * s
    elif fault == "BEARING":
        f["vibration_kurtosis"] += 4 * s
        f["crest_factor"] += 1.4 * s
        f["vibration_peak"] = f["vibration_rms"] * f["crest_factor"]
        f["acoustic_rms"] *= 1 + 0.6 * s; f["acoustic_spectral_energy"] *= (1 + 0.6 * s) ** 2
        f["mfcc_2"] -= 6 * s; f["mfcc_3"] += 4 * s
        f["temperature"] += 6 * s; f["temperature_rate"] += 0.4 * s
    elif fault == "ELECTRICAL":
        f["current_variation"] *= 1 + 3 * s
        f["current_peak"] *= 1 + 0.15 * s
        f["temperature"] += 2 * s


def make_run(rng, run_id, machine_id, p, label, role, n, t0, severity=0.0):
    rows, phase = [], rng.randrange(90)
    for i in range(n):
        load = load_at(i, phase)
        f = normal_features(rng, p, load)
        fault_active = label != "NORMAL" and i >= FAULT_ONSET
        if fault_active:
            apply_fault(f, label, severity * min(1.0, (i - FAULT_ONSET + 1) / FAULT_RAMP), load > 0, p)
        quality = "OK"
        if rng.random() < 0.01:                       # occasional temperature probe dropout
            f["temperature"] = f["temperature_rate"] = None
            quality = "SENSOR_ERROR"
        row = {"run_id": run_id, "machine_id": machine_id, "label": label, "role": role, "mode": "DEMO",
               "window_index": i, "window_end": (t0 + timedelta(seconds=2 * (i + 1))).isoformat(),
               "fault_active": int(fault_active), "quality_status": quality}
        row.update({k: (None if f[k] is None else round(f[k], 6)) for k in FEATURE_NAMES})
        rows.append(row)
    return rows


def generate(machines: int, seed: int, out: Path) -> None:
    rng = random.Random(seed)
    random.seed(seed)
    t0 = datetime(2026, 12, 1, tzinfo=timezone.utc)
    rows = []
    for m in range(1, machines + 1):
        machine_id = f"SYN-M{m:02d}"
        p = machine_profile(rng)
        rows += make_run(rng, f"{machine_id}-COMM", machine_id, p, "NORMAL", "COMMISSIONING",
                         COMMISSIONING_WINDOWS, t0)
        for k in range(2):
            rows += make_run(rng, f"{machine_id}-NORMAL{k + 1}", machine_id, p, "NORMAL", "TEST", RUN_WINDOWS, t0)
        for fault in FAULTS:
            rows += make_run(rng, f"{machine_id}-{fault}", machine_id, p, fault, "TEST", RUN_WINDOWS, t0,
                             severity=rng.uniform(0.6, 1.0))

    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if v is None else v) for k, v in r.items()})
    runs = len({r["run_id"] for r in rows})
    print(f"Wrote {len(rows)} SYNTHETIC windows ({runs} runs, {machines} machines) to {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Generate a synthetic labelled dataset (DEMO)")
    ap.add_argument("--machines", type=int, default=6)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args()
    generate(a.machines, a.seed, a.out)
