"""
SUMA-TEX feature specification (version 1.0).

This file is the single source of truth for the 17-parameter
machine-condition feature vector defined in:
    Paper 1, Table III  (sensing and feature extraction)
    Paper 2, Fig. 2     (intelligence layer input)

Every other part of the system (ESP32 payload, API schemas, database,
ML feature order, dashboard, chatbot) must use the names and order
defined here. Do not rename or reorder a feature without updating all
dependent modules and bumping FEATURE_SPEC_VERSION.

Plausible ranges
----------------
`valid_min` / `valid_max` are PHYSICAL PLAUSIBILITY limits taken from
sensor datasheets and sampling limits. They catch broken sensors and
corrupted packets. They are NOT fault thresholds: a value inside the
range can still be abnormal for a given machine (that is the job of the
machine-specific baseline in Paper 2).

Run this file directly to print the table:
    python -m services.features.feature_spec
"""

from dataclasses import dataclass
from typing import Dict, List, Optional


FEATURE_SPEC_VERSION = "1.0"

# Observation window settings from Paper 1, Table II (current is a proposal).
SAMPLING = {
    "vibration":   {"sensor": "MPU6050",     "interface": "I2C",      "rate_hz": 1000, "window": 512, "overlap": 0.5},
    "acoustic":    {"sensor": "MAX4466",     "interface": "ADC",      "rate_hz": 8000, "window": 512, "overlap": 0.0},
    "temperature": {"sensor": "DS18B20",     "interface": "1-Wire",   "rate_hz": 0.5,  "window": 5,   "overlap": None},
    "current":     {"sensor": "SCT-013-000", "interface": "ADC",      "rate_hz": 1000, "window": 512, "overlap": 0.0},
}

# Proposed: one feature vector every 2 s (decisions log #5, not yet confirmed).
OBSERVATION_PERIOD_S = 2.0


@dataclass(frozen=True)
class FeatureDef:
    index: int                 # position in the model input vector (1-based, as in Table III)
    name: str                  # field name used everywhere in the software
    modality: str              # vibration | acoustic | temperature | current
    label: str                 # human-readable name for the dashboard
    unit: str                  # unit shown on the dashboard ("" = dimensionless)
    domain: str                # Time | Frequency | Spectral (Paper 1, Table III)
    formula: str               # how the ESP32 computes it
    valid_min: Optional[float] # physical plausibility limit (None = no limit)
    valid_max: Optional[float]


FEATURES: List[FeatureDef] = [
    # ---------------- Vibration (MPU6050, vector magnitude after 10 Hz high-pass) ----------------
    FeatureDef(1,  "vibration_rms",             "vibration",   "Vibration RMS",             "g",      "Time",
               "sqrt(sum(x^2)/N)",                                  0.0, 16.0),
    FeatureDef(2,  "vibration_peak",            "vibration",   "Vibration Peak",            "g",      "Time",
               "max(|x|)",                                          0.0, 16.0),
    FeatureDef(3,  "crest_factor",              "vibration",   "Crest Factor",              "",       "Time",
               "peak / rms",                                        0.0, 100.0),
    FeatureDef(4,  "vibration_kurtosis",        "vibration",   "Kurtosis",                  "",       "Time",
               "m4 / m2^2 (Pearson; convention to be confirmed)",  0.0, 1000.0),
    FeatureDef(5,  "dominant_frequency",        "vibration",   "Dominant Frequency",        "Hz",     "Frequency",
               "argmax |FFT(x)|, DC excluded",                      0.0, 500.0),
    FeatureDef(6,  "vibration_spectral_energy", "vibration",   "Vibration Spectral Energy", "",       "Frequency",
               "sum(|X(k)|^2)/N (normalisation to be confirmed)",  0.0, None),

    # ---------------- Acoustic (MAX4466 electret mic, fixed gain, DC removed, Hamming window) ----------------
    FeatureDef(7,  "acoustic_rms",              "acoustic",    "Acoustic RMS",              "V",      "Time",
               "sqrt(sum(x^2)/N)",                                  0.0, 1.65),
    FeatureDef(8,  "zcr",                       "acoustic",    "Zero Crossing Rate",        "",       "Time",
               "count(x[i]*x[i+1] < 0) / (N-1)",                    0.0, 1.0),
    FeatureDef(9,  "mfcc_1",                    "acoustic",    "MFCC-1",                    "",       "Spectral",
               "mel filterbank -> log -> DCT, coefficient 1",      None, None),
    FeatureDef(10, "mfcc_2",                    "acoustic",    "MFCC-2",                    "",       "Spectral",
               "mel filterbank -> log -> DCT, coefficient 2",      None, None),
    FeatureDef(11, "mfcc_3",                    "acoustic",    "MFCC-3",                    "",       "Spectral",
               "mel filterbank -> log -> DCT, coefficient 3",      None, None),
    FeatureDef(12, "acoustic_spectral_energy",  "acoustic",    "Acoustic Spectral Energy",  "",       "Frequency",
               "sum(|X(k)|^2)/N",                                   0.0, None),

    # ---------------- Temperature (DS18B20, 5-sample moving average) ----------------
    FeatureDef(13, "temperature",               "temperature", "Temperature",               "°C",     "Time",
               "5-sample moving average",                           -55.0, 125.0),
    FeatureDef(14, "temperature_rate",          "temperature", "Temperature Rate",          "°C/min", "Time",
               "delta(avg) / delta(t)",                             -60.0, 60.0),

    # ---------------- Current (SCT-013-000 via burden resistor) ----------------
    FeatureDef(15, "current_rms",               "current",     "Current RMS",               "A",      "Time",
               "sqrt(sum(i^2)/N) after calibration",                0.0, 100.0),
    FeatureDef(16, "current_peak",              "current",     "Current Peak",              "A",      "Time",
               "max(|i|)",                                          0.0, 141.5),
    FeatureDef(17, "current_variation",         "current",     "Current Variation",         "A",      "Time",
               "std(i) within the window",                          0.0, 100.0),
]

# Model input order. ML code must build vectors in exactly this order.
FEATURE_NAMES: List[str] = [f.name for f in FEATURES]

FEATURES_BY_NAME: Dict[str, FeatureDef] = {f.name: f for f in FEATURES}

MODALITIES: List[str] = ["vibration", "acoustic", "temperature", "current"]

FEATURES_BY_MODALITY: Dict[str, List[str]] = {
    m: [f.name for f in FEATURES if f.modality == m] for m in MODALITIES
}


def _self_check() -> None:
    assert len(FEATURES) == 17, "Paper 1 defines exactly 17 features"
    assert len(set(FEATURE_NAMES)) == 17, "feature names must be unique"
    assert [f.index for f in FEATURES] == list(range(1, 18)), "indexes must be 1..17 in order"
    counts = {m: len(v) for m, v in FEATURES_BY_MODALITY.items()}
    assert counts == {"vibration": 6, "acoustic": 6, "temperature": 2, "current": 3}, counts


_self_check()


if __name__ == "__main__":
    print(f"SUMA-TEX feature spec v{FEATURE_SPEC_VERSION} - {len(FEATURES)} features\n")
    print(f"{'#':>2}  {'name':<27}{'modality':<13}{'unit':<8}{'domain':<10}valid range")
    print("-" * 78)
    for f in FEATURES:
        lo = "-" if f.valid_min is None else f"{f.valid_min:g}"
        hi = "-" if f.valid_max is None else f"{f.valid_max:g}"
        print(f"{f.index:>2}  {f.name:<27}{f.modality:<13}{f.unit:<8}{f.domain:<10}{lo} .. {hi}")
    print("\nPer modality:", {m: len(v) for m, v in FEATURES_BY_MODALITY.items()})
    print("Self-check passed.")
