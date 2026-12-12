"""
Dataset format shared by the exporter, the synthetic generator, the
evaluation script and the classifier training.

One CSV row = one feature window.

    run_id         one recording session; splits are ALWAYS made by run
    machine_id     the machine (each machine has its own baseline)
    label          NORMAL | IMBALANCE | MISALIGNMENT | LOOSENESS | BEARING | BELT_PULLEY | ELECTRICAL | OTHER
    role           COMMISSIONING (normal data used to learn the baseline) | TEST
    mode           REAL (hardware) | DEMO (synthetic)
    window_index   0, 1, 2 ... within the run
    window_end     ISO time (UTC)
    fault_active   1 if the fault is present in this window, else 0
    quality_status OK | PARTIAL | SENSOR_ERROR
    <17 features>  in feature_spec order; empty cell = missing (never 0)
"""

import pandas as pd

from services.features.feature_spec import FEATURE_NAMES

META_COLUMNS = ["run_id", "machine_id", "label", "role", "mode", "window_index",
                "window_end", "fault_active", "quality_status"]
COLUMNS = META_COLUMNS + FEATURE_NAMES


def load_dataset(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    missing = [c for c in COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"{path} is missing columns: {missing}")
    df = df.sort_values(["run_id", "window_index"]).reset_index(drop=True)
    commissioning = df[df["role"] == "COMMISSIONING"]
    no_baseline = sorted(set(df["machine_id"]) - set(commissioning["machine_id"]))
    if no_baseline:
        raise ValueError(f"machines without a COMMISSIONING (normal) run: {no_baseline}")
    return df


def dataset_mode(df: pd.DataFrame) -> str:
    modes = set(df["mode"])
    return "REAL" if modes == {"REAL"} else ("DEMO" if modes == {"DEMO"} else "MIXED")
