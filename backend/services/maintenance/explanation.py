"""
Explainable condition output (Paper 2, Section VII-B).

Three things are kept strictly separate, so an operator never confuses a
measurement with a guess:

    observed              what was MEASURED: which features moved, how far, which way
    possible_causes       what that pattern CAN indicate (hedged, never a diagnosis)
    suggested_inspection  what a technician could CHECK

The cause and inspection hints follow the expected feature trends of
Paper 1, Table IV. Different faults can produce similar patterns, so the
text always says "may" and lists several possibilities.
"""

from typing import Dict, List, Optional

from services.features.feature_spec import FEATURES_BY_NAME

TOP_N = 3
MIN_Z_TO_MENTION = 2.0

NOTE = ("These are possible causes based on deviations from this machine's own normal "
        "behaviour, not a confirmed diagnosis. Inspect the machine before acting.")

# (features that rose, cause text, inspection text). A rule fires when ANY listed feature
# is among the top deviating features AND rose above the baseline.
RULES = [
    ({"vibration_kurtosis", "crest_factor", "vibration_peak"},
     "Impulsive vibration (sharp shocks), which may come from bearing surface damage or mechanical looseness.",
     "Check the bearing nearest the vibration sensor (noise, play, grease) and tighten mounting bolts."),
    ({"vibration_rms", "vibration_spectral_energy"},
     "Higher overall vibration, which may come from imbalance, misalignment, belt problems or looseness.",
     "Check shaft and pulley alignment, belt tension and wear, and mounting bolts."),
    ({"acoustic_rms", "acoustic_spectral_energy", "zcr", "mfcc_2", "mfcc_3"},
     "Louder or rougher machine sound, which may come from friction, poor lubrication or rubbing parts.",
     "Listen near bearings, gears and belt; check lubrication."),
    ({"temperature", "temperature_rate"},
     "Heating at the sensor location, which may come from friction, lubrication problems or overload.",
     "Check lubrication and the bearing housing temperature with a hand-held thermometer."),
    ({"current_rms", "current_peak"},
     "The motor is drawing more current, which may come from mechanical drag or overload.",
     "Check for jammed or dragging parts and compare motor current with the nameplate rating."),
    ({"current_variation"},
     "Unsteady motor current, which may come from supply variation, intermittent load or an electrical problem.",
     "Check supply voltage stability, motor terminals and connections (qualified electrician only)."),
]


def _describe(name: str, z: float, value: float, mean: float, state: str) -> str:
    f = FEATURES_BY_NAME[name]
    direction = "above" if z > 0 else "below"
    unit = f" {f.unit}" if f.unit else ""
    return (f"{f.label} is {abs(z):.1f}σ {direction} this machine's normal {state} baseline "
            f"({value:.3g}{unit} vs normal {mean:.3g}{unit}).")


def top_features(z: Dict[str, Optional[float]], features: Dict[str, Optional[float]],
                 stats: Dict[str, dict]) -> List[dict]:
    ranked = sorted((n for n, v in z.items() if v is not None), key=lambda n: abs(z[n]), reverse=True)
    return [
        {"name": n, "label": FEATURES_BY_NAME[n].label, "z": round(z[n], 2),
         "value": features[n], "baseline_mean": stats[n]["mean"]}
        for n in ranked[:TOP_N]
    ]


def explain(status: str, top: List[dict], state: str, missing: List[str]) -> dict:
    if status in ("NORMAL", "INSUFFICIENT_DATA", "MACHINE_OFF"):
        return {}

    if status == "SENSOR_ERROR":
        labels = ", ".join(FEATURES_BY_NAME[n].label for n in missing[:6]) or "current (operating state unknown)"
        return {
            "observed": [f"No usable data for: {labels}."],
            "possible_causes": ["A sensor, its cable or its connection to the ESP32 may be faulty. "
                                "This is a monitoring problem, not a machine fault."],
            "suggested_inspection": ["Check the sensor wiring and connector, then the ESP32 serial log."],
            "note": "Machine condition cannot be fully assessed until the sensor works again.",
        }

    strong = [t for t in top if abs(t["z"]) >= MIN_Z_TO_MENTION]
    observed = [_describe(t["name"], t["z"], t["value"], t["baseline_mean"], state) for t in strong]

    risen = {t["name"] for t in strong if t["z"] > 0}
    causes, inspections = [], []
    for names, cause, inspection in RULES:
        if names & risen:
            causes.append(cause)
            inspections.append(inspection)
    if not causes:
        causes.append("A change from this machine's normal behaviour that does not match a known pattern.")
        inspections.append("Do a general visual and listening check of the machine.")

    return {"observed": observed, "possible_causes": causes, "suggested_inspection": inspections, "note": NOTE}
