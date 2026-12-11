"""
SUMA-TEX V2 — Per-Sensor Specialized AI Models

Trains 4 independent classifiers, each on its own feature subset:

    Vibration (9 features) → 6-class model
    Acoustic  (5 features) → 6-class model
    Thermal   (3 features) → 6-class model
    Current   (4 features) → 6-class model

Each model outputs probabilities for:
    HEALTHY, BEARING, MISALIGNMENT, IMBALANCE, LOOSENING, ELECTRICAL

Saved to: ml/models/sensor_<name>_model.pkl + _scaler.pkl
"""

import joblib
import pandas as pd
from pathlib import Path
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report


DATASET = "ml/data/dataset.csv"
MODELS_DIR = "ml/models"


# Feature groups per sensor
SENSOR_FEATURES = {
    "vibration": [
        "vibration_rms", "vibration_peak", "crest_factor",
        "dominant_frequency", "vibration_spectral_energy",
        "amp_1x_rpm", "amp_2x_rpm", "amp_05x_rpm", "amp_bpfo",
    ],
    "acoustic": [
        "acoustic_rms", "zcr", "mfcc_1", "mfcc_2",
        "acoustic_spectral_energy",
    ],
    "thermal": [
        "temperature", "temperature_trend", "temperature_rate",
    ],
    "current": [
        "current_rms", "current_peak", "current_variation",
        "current_thd",
    ],
}


def train_one(name: str, feature_cols: list, df: pd.DataFrame):
    print(f"\n[{name.upper()}]  features={len(feature_cols)}")

    X = df[feature_cols].values
    y = df["label"].values

    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )

    scaler = StandardScaler()
    X_tr_s = scaler.fit_transform(X_tr)
    X_te_s = scaler.transform(X_te)

    model = RandomForestClassifier(
        n_estimators=200,
        max_depth=None,
        min_samples_split=4,
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_tr_s, y_tr)

    y_pred = model.predict(X_te_s)
    acc = accuracy_score(y_te, y_pred)

    print(f"  accuracy = {acc:.4f}")

    joblib.dump(model, f"{MODELS_DIR}/sensor_{name}_model.pkl")
    joblib.dump(scaler, f"{MODELS_DIR}/sensor_{name}_scaler.pkl")

    return acc


def train_all():
    print("Loading dataset...")
    df = pd.read_csv(DATASET)
    print(f"Samples: {len(df)}")
    print("Classes:", sorted(df["label"].unique()))

    Path(MODELS_DIR).mkdir(parents=True, exist_ok=True)

    results = {}
    for name, cols in SENSOR_FEATURES.items():
        results[name] = train_one(name, cols, df)

    print("\n========== Summary ==========")
    for name, acc in results.items():
        print(f"  {name:12s}  accuracy = {acc:.4f}")

    print("\nSaved 8 files to ml/models/")


if __name__ == "__main__":
    train_all()