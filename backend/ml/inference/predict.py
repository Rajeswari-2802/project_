"""Two-stage prediction pipeline."""

import joblib
import numpy as np

from ml.data.generate_synthetic import FEATURE_NAMES


MODELS_DIR = "ml/models"


class SumaTexPredictor:
    def __init__(self):
        self.anomaly_model = joblib.load(f"{MODELS_DIR}/anomaly_model.pkl")
        self.anomaly_scaler = joblib.load(f"{MODELS_DIR}/anomaly_scaler.pkl")
        self.classifier = joblib.load(f"{MODELS_DIR}/classifier_model.pkl")
        self.classifier_scaler = joblib.load(f"{MODELS_DIR}/classifier_scaler.pkl")

    def predict(self, features: dict) -> dict:
        x = np.array([[features.get(n, 0.0) for n in FEATURE_NAMES]])

        # Stage 1
        xs_a = self.anomaly_scaler.transform(x)
        anomaly_flag = int(self.anomaly_model.predict(xs_a)[0])
        anomaly_score = float(-self.anomaly_model.score_samples(xs_a)[0])
        is_anomaly = anomaly_flag == -1

        # Stage 2
        xs_c = self.classifier_scaler.transform(x)
        probs = self.classifier.predict_proba(xs_c)[0]
        classes = self.classifier.classes_
        prob_map = {c: float(p) for c, p in zip(classes, probs)}

        top_fault = max(prob_map, key=prob_map.get)
        top_conf = prob_map[top_fault]
        healthy_prob = prob_map.get("HEALTHY", 0.0)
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
            "health_score": health_score,
            "condition": condition,
            "top_fault": top_fault,
            "top_confidence": round(top_conf, 4),
            "fault_probabilities": {k: round(v, 4) for k, v in prob_map.items()},
        }


_predictor = None


def predict(features: dict) -> dict:
    global _predictor
    if _predictor is None:
        _predictor = SumaTexPredictor()
    return _predictor.predict(features)