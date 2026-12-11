"""
SUMA-TEX V2 — Fusion Meta-Learner

Stacking approach:
    1. Load the 4 per-sensor models
    2. Get each model's 6-class probability output for every sample
    3. Concatenate 4 x 6 = 24 values -> meta-features
    4. Train a meta-classifier on these 24 values

The meta-learner learns how much to trust each sensor model.
"""

import joblib
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report


DATASET = "ml/data/dataset.csv"
MODELS_DIR = "ml/models"

SENSORS = ["vibration", "acoustic", "thermal", "current"]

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


def load_models():
    models = {}
    for name in SENSORS:
        model = joblib.load(f"{MODELS_DIR}/sensor_{name}_model.pkl")
        scaler = joblib.load(f"{MODELS_DIR}/sensor_{name}_scaler.pkl")
        models[name] = (model, scaler)
    return models


def build_meta_features(df, models):
    """For each sample, get 6 probs from each of 4 sensor models."""
    columns = []
    matrices = []

    for name in SENSORS:
        model, scaler = models[name]
        X = df[SENSOR_FEATURES[name]].values
        X_s = scaler.transform(X)
        probs = model.predict_proba(X_s)   # shape (n, 6)
        matrices.append(probs)
        # Column names for clarity
        classes = model.classes_
        columns.extend([f"{name}_{c}" for c in classes])

    meta = np.hstack(matrices)             # (n, 24)
    return pd.DataFrame(meta, columns=columns)


def train():
    print("Loading dataset...")
    df = pd.read_csv(DATASET)
    y = df["label"].values

    print("Loading 4 per-sensor models...")
    models = load_models()

    print("Building meta-features (4 sensors x 6 classes = 24 values)...")
    meta_X = build_meta_features(df, models)
    print(f"Meta-feature shape: {meta_X.shape}")

    X_tr, X_te, y_tr, y_te = train_test_split(
        meta_X.values, y, test_size=0.25, random_state=42, stratify=y
    )

    print("\nTraining fusion meta-learner (Logistic Regression)...")
    fusion = LogisticRegression(
        max_iter=2000,
    )
    fusion.fit(X_tr, y_tr)

    y_pred = fusion.predict(X_te)
    acc = accuracy_score(y_te, y_pred)

    print(f"\nFusion accuracy: {acc:.4f}\n")
    print("Classification Report:")
    print(classification_report(y_te, y_pred))

    Path(MODELS_DIR).mkdir(parents=True, exist_ok=True)
    joblib.dump(fusion, f"{MODELS_DIR}/fusion_model.pkl")
    print(f"Saved: {MODELS_DIR}/fusion_model.pkl")


if __name__ == "__main__":
    train()