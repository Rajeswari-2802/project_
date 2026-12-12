"""
DEMO device simulator: pretends to be one ESP32-S3 per loom.

Every 2 s it sends a payload v1 message (17 features) to POST /api/telemetry,
exactly like the real firmware will. Every message is marked "mode": "DEMO",
so simulated numbers can never be mistaken for real measurements.

    python device_simulator.py                   # all looms in device_keys.json
    python device_simulator.py --machines LOOM-001 LOOM-003
    python device_simulator.py --drift-after 5   # LOOM-003 starts degrading after 5 min

Run seed_devices.py first. The backend must be running.

What each demo loom does (all values are SYNTHETIC):
    LOOM-001  healthy, steady
    LOOM-002  healthy, but its temperature sensor sometimes disconnects
              (tests that missing data is flagged, never treated as normal)
    LOOM-003  healthy at first, then a slow bearing-like drift:
              vibration RMS, kurtosis, acoustic energy and temperature creep up
    LOOM-004  healthy at first, then unsteady motor current (2 min after the drift starts)
All looms switch between IDLE, RUN and HIGH_LOAD so that operating-state
detection (Step 5) has something to detect.
"""

import argparse
import json
import random
import time
from collections import deque
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx

from services.features.feature_spec import OBSERVATION_PERIOD_S

KEY_FILE = Path(__file__).with_name("device_keys.json")
FIRMWARE_VERSION = "sim-1.0"
BUFFER_LIMIT = 300  # like the ESP32 ring buffer: keep at most ~10 min of unsent windows


# ---------------- operating-state schedule ----------------

def operating_state(t_s: float, offset: float) -> str:
    """Repeating 3-minute cycle: 20 s idle, 130 s run, 30 s high load."""
    phase = (t_s + offset) % 180
    if phase < 20:
        return "IDLE"
    if phase < 150:
        return "RUN"
    return "HIGH_LOAD"


LOAD = {"IDLE": 0.0, "RUN": 1.0, "HIGH_LOAD": 1.35}


def g(mean: float, sd: float) -> float:
    return random.gauss(mean, sd)


def make_features(machine_id: str, state: str, t_s: float, drift_after_s: float) -> tuple:
    """Return (features, quality) for one window. Synthetic DEMO values only."""
    load = LOAD[state]
    running = load > 0

    # Slow fault growth for LOOM-003 after the warm-up period (0 -> 1 over ~20 min).
    drift = 0.0
    if machine_id == "LOOM-003" and t_s > drift_after_s:
        drift = min(1.0, (t_s - drift_after_s) / 1200.0)

    # ---- vibration (g) ----
    v_rms = (0.30 * load + 0.02) * (1 + 0.9 * drift) * g(1, 0.04)
    kurt = g(3.1, 0.15) + 4.0 * drift if running else g(3.0, 0.3)
    crest = g(3.2, 0.15) + 1.6 * drift
    features = {
        "vibration_rms": v_rms,
        "vibration_peak": v_rms * crest,
        "crest_factor": crest,
        "vibration_kurtosis": kurt,
        "dominant_frequency": g(24.0, 0.3) if running else g(50.0, 8.0),
        "vibration_spectral_energy": (v_rms ** 2) * 256 * g(1, 0.05),
    }

    # ---- acoustic (V at ADC) ----
    a_rms = (0.06 * load + 0.01) * (1 + 0.6 * drift) * g(1, 0.05)
    features.update({
        "acoustic_rms": a_rms,
        "zcr": g(0.12, 0.01) + 0.04 * drift,
        "mfcc_1": g(-220 + 25 * load, 4),
        "mfcc_2": g(48, 3) - 6 * drift,
        "mfcc_3": g(-10, 2) + 4 * drift,
        "acoustic_spectral_energy": (a_rms ** 2) * 256 * g(1, 0.06),
    })

    # ---- temperature (°C) ----
    temp = 34 + 6 * load + 7 * drift + g(0, 0.15)
    features.update({
        "temperature": temp,
        "temperature_rate": g(0.0, 0.08) + 0.5 * drift,
    })

    # ---- current (A) ----
    i_rms = (3.8 * load + 0.3) * g(1, 0.02)
    i_var = 0.10 * load + 0.02
    # LOOM-004: unsteady current starts a little after LOOM-003's drift.
    if machine_id == "LOOM-004" and running and t_s > drift_after_s + 120:
        i_rms *= 1.08
        i_var *= 3.0 + abs(g(0, 1.0))
    features.update({
        "current_rms": i_rms,
        "current_peak": i_rms * 1.414 * g(1, 0.02),
        "current_variation": abs(g(i_var, i_var * 0.1)),
    })

    quality = {"vibration": "OK", "acoustic": "OK", "temperature": "OK", "current": "OK"}

    # LOOM-002: the temperature probe disconnects in about 1 window out of 25.
    if machine_id == "LOOM-002" and random.random() < 0.04:
        quality["temperature"] = "DISCONNECTED"
        features["temperature"] = None
        features["temperature_rate"] = None

    return {k: (round(v, 5) if v is not None else None) for k, v in features.items()}, quality


def main() -> None:
    parser = argparse.ArgumentParser(description="SUMA-TEX DEMO device simulator (payload v1)")
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--machines", nargs="*", help="only these machine IDs")
    parser.add_argument("--period", type=float, default=OBSERVATION_PERIOD_S, help="seconds between windows")
    parser.add_argument("--drift-after", type=float, default=10.0, help="minutes before LOOM-003 starts drifting")
    args = parser.parse_args()

    if not KEY_FILE.exists():
        raise SystemExit("device_keys.json not found. Run:  python seed_devices.py")
    devices = json.loads(KEY_FILE.read_text())
    if args.machines:
        devices = {d: v for d, v in devices.items() if v["machine_id"] in args.machines}
    if not devices:
        raise SystemExit("No matching devices in device_keys.json.")

    seq = {d: 0 for d in devices}
    offsets = {d: random.uniform(0, 180) for d in devices}
    pending = {d: deque(maxlen=BUFFER_LIMIT) for d in devices}
    start = time.monotonic()
    drift_after_s = args.drift_after * 60

    print("SUMA-TEX DEMO device simulator  (mode=DEMO, synthetic values)")
    print(f"Sending to {args.url}/api/telemetry every {args.period:g} s.  Ctrl+C to stop.\n")

    with httpx.Client(base_url=args.url, timeout=5.0) as client:
        while True:
            tick_start = time.monotonic()
            t_s = tick_start - start
            now = datetime.now(timezone.utc)
            line = []

            for device_id, info in devices.items():
                machine_id = info["machine_id"]
                state = operating_state(t_s, offsets[device_id])
                features, quality = make_features(machine_id, state, t_s, drift_after_s)
                pending[device_id].append({
                    "schema_version": "1.0",
                    "device_id": device_id,
                    "machine_id": machine_id,
                    "seq": seq[device_id],
                    "window_start": (now - timedelta(seconds=args.period)).isoformat(),
                    "window_end": now.isoformat(),
                    "mode": "DEMO",
                    "firmware_version": FIRMWARE_VERSION,
                    "features": features,
                    "quality": quality,
                })
                seq[device_id] += 1

                # Send everything waiting, oldest first; stop at the first failure and retry next tick.
                sent, note = 0, ""
                while pending[device_id]:
                    msg = pending[device_id][0]
                    try:
                        r = client.post("/api/telemetry", json=msg, headers={"X-Device-Key": info["key"]})
                    except httpx.HTTPError:
                        note = f"backend unreachable, {len(pending[device_id])} buffered"
                        break
                    if r.status_code in (200, 201):
                        pending[device_id].popleft()
                        sent += 1
                        if r.status_code == 201:
                            body = r.json()
                            note = body.get("condition_status") or ""
                            if body.get("quality_status") != "OK":
                                note = f"{note} {body['quality_status']}".strip()
                    elif r.status_code == 401:
                        raise SystemExit(f"{device_id}: key rejected. Run seed_devices.py again.")
                    else:
                        note = f"rejected {r.status_code}: {r.text[:120]}"
                        pending[device_id].popleft()  # a bad message will never succeed; drop it
                line.append(f"{machine_id}:{state[:4]}{'(' + note + ')' if note else ''}")

            print(f"[{now.astimezone().strftime('%H:%M:%S')}] " + "  ".join(line))
            time.sleep(max(0.0, args.period - (time.monotonic() - tick_start)))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped.")
