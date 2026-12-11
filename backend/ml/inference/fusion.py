"""
SUMA-TEX V2 — Full two-level inference.

    24 raw features
        │
        ├─► vibration model  → 6 probs
        ├─► acoustic model   → 6 probs
        ├─► thermal model    → 6 probs
        ├─► current model    → 6 probs
        │
        └─► fusion model     → final diagnosis

Also computes:
    - anomaly score (Stage 1 Isolation Forest)
    - health score (100 x P(HEALTHY))
    - per-sensor contributions for explainability
"""

import joblib
import numpy as np

from ml.data.generate_synthetic import FEATURE_NAMES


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


class FusionPredictor:
    def __init__(self):
        # Anomaly (Stage 1)
        self.anomaly_model = joblib.load(f"{MODELS_DIR}/anomaly_model.pkl")
        self.anomaly_scaler = joblib.load(f"{MODELS_DIR}/anomaly_scaler.pkl")

        # Per-sensor models
        self.sensor_models = {}
        for name in SENSORS:
            self.sensor_models[name] = {
                "model": joblib.load(f"{MODELS_DIR}/sensor_{name}_model.pkl"),
                "scaler": joblib.load(f"{MODELS_DIR}/sensor_{name}_scaler.pkl"),
            }

        # Fusion
        self.fusion = joblib.load(f"{MODELS_DIR}/fusion_model.pkl")

    def predict(self, features: dict) -> dict:
        # ---------- Anomaly (Stage 1) ----------
        x_full = np.array([[features.get(n, 0.0) for n in FEATURE_NAMES]])
        x_full_s = self.anomaly_scaler.transform(x_full)
        anomaly_flag = int(self.anomaly_model.predict(x_full_s)[0])
        anomaly_score = float(-self.anomaly_model.score_samples(x_full_s)[0])
        is_anomaly = anomaly_flag == -1

        # ---------- Per-sensor probabilities ----------
        sensor_probs = {}
        meta_vector = []

        for name in SENSORS:
            m = self.sensor_models[name]
            x = np.array([[features.get(f, 0.0) for f in SENSOR_FEATURES[name]]])
            x_s = m["scaler"].transform(x)
            probs = m["model"].predict_proba(x_s)[0]
            classes = m["model"].classes_

            prob_map = {c: float(p) for c, p in zip(classes, probs)}
            sensor_probs[name] = prob_map

            # Order matters — must match training column order
            meta_vector.extend([prob_map.get(c, 0.0) for c in sorted(classes)])

        # ---------- Fusion ----------
        meta = np.array([meta_vector])
        fusion_probs = self.fusion.predict_proba(meta)[0]
        fusion_classes = self.fusion.classes_
        fusion_map = {c: float(p) for c, p in zip(fusion_classes, fusion_probs)}

        top_class = max(fusion_map, key=fusion_map.get)
        top_conf = fusion_map[top_class]
        healthy_prob = fusion_map.get("HEALTHY", 0.0)
        health_score = round(healthy_prob * 100, 1)

        if health_score >= 85:
            condition = "HEALTHY"
        elif health_score >= 65:
            condition = "WATCH"
        elif health_score >= 45:
            condition = "WARNING"
        else:
            condition = "CRITICAL"

        return {
            "is_anomaly": is_anomaly,
            "anomaly_score": round(anomaly_score, 4),
            "condition": condition,
            "health_score": health_score,
            "top_fault": top_class,
            "top_confidence": round(top_conf, 4),
            "fusion_probabilities": {k: round(v, 4) for k, v in fusion_map.items()},
            "sensor_probabilities": {
                name: {k: round(v, 4) for k, v in probs.items()}
                for name, probs in sensor_probs.items()
            },
        }


_predictor = None


def fusion_predict(features: dict) -> dict:
    global _predictor
    if _predictor is None:
        _predictor = FusionPredictor()
    return _predictor.predict(features)