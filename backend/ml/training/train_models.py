"""Train both ML models — anomaly detector + fault classifier."""

import joblib
import pandas as pd
from pathlib import Path
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report

from ml.data.generate_synthetic import FEATURE_NAMES


DATASET = "ml/data/dataset.csv"
MODELS_DIR = "ml/models"


def train():
    print("Loading dataset...")
    df = pd.read_csv(DATASET)
    X = df[FEATURE_NAMES].values
    y = df["label"].values

    Path(MODELS_DIR).mkdir(parents=True, exist_ok=True)

    # ---------- Stage 1: Anomaly Detector ----------
    print("\n[Stage 1] Training Isolation Forest on healthy data...")
    X_healthy = df[df["label"] == "HEALTHY"][FEATURE_NAMES].values
    scaler_a = StandardScaler()
    Xh = scaler_a.fit_transform(X_healthy)

    anomaly = IsolationForest(n_estimators=200, contamination=0.05, random_state=42, n_jobs=-1)
    anomaly.fit(Xh)

    joblib.dump(anomaly, f"{MODELS_DIR}/anomaly_model.pkl")
    joblib.dump(scaler_a, f"{MODELS_DIR}/anomaly_scaler.pkl")
    print("Saved anomaly_model.pkl + anomaly_scaler.pkl")

    # ---------- Stage 2: Classifier ----------
    print("\n[Stage 2] Training Random Forest classifier on all data...")
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=42, stratify=y)

    scaler_c = StandardScaler()
    X_tr_s = scaler_c.fit_transform(X_tr)
    X_te_s = scaler_c.transform(X_te)

    clf = RandomForestClassifier(n_estimators=300, random_state=42, n_jobs=-1)
    clf.fit(X_tr_s, y_tr)

    y_pred = clf.predict(X_te_s)
    acc = accuracy_score(y_te, y_pred)
    print(f"Accuracy: {acc:.4f}")
    print(classification_report(y_te, y_pred))

    joblib.dump(clf, f"{MODELS_DIR}/classifier_model.pkl")
    joblib.dump(scaler_c, f"{MODELS_DIR}/classifier_scaler.pkl")
    print("Saved classifier_model.pkl + classifier_scaler.pkl")

    print("\nTraining complete.")


if __name__ == "__main__":
    train()