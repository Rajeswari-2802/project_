"""
Optional fault-CATEGORY classifier (Paper 2, Section VI: supervised option).

    python -m ml.training.train_fault_classifier --data ml/datasets/synthetic_runs.csv

Detecting that something is wrong is the job of the baseline engine. This
model only tries to suggest WHICH kind of fault a confirmed deviation looks
like, so it is trained on deviation patterns rather than raw values:

  input   the 17 z-scores of each window against ITS OWN machine's commissioning
          baseline for the same operating state, so the model learns patterns that
          transfer between machines
  model   HistGradientBoostingClassifier: handles missing values natively, so
          missing data is NOT filled with zero or any guess
  test    leave-one-machine-out cross-validation: every score comes from a machine
          the model never saw during training (no leakage between runs or machines)
  windows RUN and HIGH_LOAD only (a fault is often invisible while idle);
          NORMAL = normal TEST runs, fault classes = windows where the fault is active

Output: ml/results/models/fault_classifier_v1.joblib + model_card.json.
The model is NOT used by the live API yet. Connect it only after it has been
validated on real recordings, and always present it as a hint, never a diagnosis.
"""

import argparse
import json
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import classification_report, confusion_matrix, f1_score

from ml.datasets.schema import dataset_mode, load_dataset
from services.features.feature_spec import FEATURE_NAMES, FEATURE_SPEC_VERSION
from services.health import config
from services.health.operating_state import classify_state

OUT = Path(__file__).resolve().parent.parent / "results" / "models"
MODEL_VERSION = "fault-classifier-1.0"


def deviation_features(df: pd.DataFrame) -> pd.DataFrame:
    """z-scores of every window against its machine's commissioning stats for the same state."""
    df = df.copy()
    df["state"] = df["current_rms"].map(lambda v: classify_state(None if pd.isna(v) else v))
    parts = []
    for (machine, state), g in df.groupby(["machine_id", "state"]):
        comm = df[(df["machine_id"] == machine) & (df["state"] == state) & (df["role"] == "COMMISSIONING")]
        if len(comm) < 10:
            continue                                   # no reliable baseline for this state
        mean = comm[FEATURE_NAMES].mean()
        scale = comm[FEATURE_NAMES].std().fillna(0) + config.EPS_ABS + config.EPS_REL * mean.abs()
        z = (g[FEATURE_NAMES] - mean) / scale
        parts.append(pd.concat([g[["run_id", "machine_id", "label", "role", "fault_active", "state"]], z], axis=1))
    return pd.concat(parts)


def training_set(df: pd.DataFrame) -> pd.DataFrame:
    z = deviation_features(df)
    z = z[(z["role"] == "TEST") & z["state"].isin(["RUN", "HIGH_LOAD"])]
    normal = z[z["label"] == "NORMAL"].assign(target="NORMAL")
    faults = z[(z["label"] != "NORMAL") & (z["fault_active"] == 1)].assign(target=lambda d: d["label"])
    return pd.concat([normal, faults], ignore_index=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    a = ap.parse_args()

    df = load_dataset(a.data)
    mode = dataset_mode(df)
    data = training_set(df)
    X, y, groups = data[FEATURE_NAMES].to_numpy(float), data["target"].to_numpy(), data["machine_id"].to_numpy()
    classes = sorted(set(y))
    print(f"{len(data)} windows, classes={dict(pd.Series(y).value_counts())}, machines={len(set(groups))}, mode={mode}")

    # Leave-one-machine-out cross-validation
    y_pred = np.empty_like(y)
    for machine in sorted(set(groups)):
        test = groups == machine
        model = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.1, random_state=0)
        model.fit(X[~test], y[~test])
        y_pred[test] = model.predict(X[test])

    macro_f1 = f1_score(y, y_pred, average="macro")
    report = classification_report(y, y_pred, labels=classes, output_dict=True, zero_division=0)
    cm = confusion_matrix(y, y_pred, labels=classes)
    print(f"\nLeave-one-machine-out macro F1 = {macro_f1:.3f}" + ("   (SYNTHETIC data)" if mode != "REAL" else ""))
    print(pd.DataFrame(cm, index=[f"true {c}" for c in classes], columns=classes).to_string())

    final = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.1, random_state=0).fit(X, y)
    OUT.mkdir(parents=True, exist_ok=True)
    joblib.dump(final, OUT / "fault_classifier_v1.joblib")
    card = {
        "model_version": MODEL_VERSION,
        "created": datetime.now().isoformat(),
        "dataset": a.data,
        "dataset_mode": mode,
        "warning": None if mode == "REAL" else
            "Trained and evaluated on SYNTHETIC data. Not validated. Do not use for decisions or report as results.",
        "input": "17 z-scores vs the machine's own commissioning baseline for the same operating state",
        "feature_order": FEATURE_NAMES,
        "feature_spec_version": FEATURE_SPEC_VERSION,
        "classes": classes,
        "evaluation": "leave-one-machine-out cross-validation",
        "macro_f1": round(float(macro_f1), 3),
        "per_class_recall": {c: round(report[c]["recall"], 3) for c in classes},
        "confusion_matrix": {"labels": classes, "matrix": cm.tolist()},
        "used_by_api": False,
    }
    (OUT / "model_card.json").write_text(json.dumps(card, indent=2), encoding="utf-8")
    print(f"\nSaved {OUT / 'fault_classifier_v1.joblib'} and model_card.json")


if __name__ == "__main__":
    main()
