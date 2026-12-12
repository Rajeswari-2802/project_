"""
Metrics for Paper 2, Table I (computed on TEST runs only).

  coverage            share of windows the method gave a verdict for
                      (the framework says INSUFFICIENT_DATA / SENSOR_ERROR instead of guessing)
  precision/recall/F1 window level: truth = fault_active, prediction = alarm (WARNING or worse)
  false alarms / hour alarm episodes (each switch from no-alarm to alarm) per hour of NORMAL test runs
  detection rate      fault runs with at least one alarm after the fault started
  mean delay (s)      time from fault start to the first alarm, over detected fault runs
"""

import pandas as pd

WINDOW_S = 2.0


def compute(df: pd.DataFrame, pred: pd.DataFrame) -> dict:
    test = df[df["role"] == "TEST"][["run_id", "window_index", "label", "fault_active"]]
    m = test.merge(pred, on=["run_id", "window_index"], how="left")
    m["positive"] = m["positive"].fillna(False).astype(bool)
    m["assessed"] = m["assessed"].fillna(False).astype(bool)

    y, p = m["fault_active"].astype(bool), m["positive"]
    tp, fp, fn = int((y & p).sum()), int((~y & p).sum()), int((y & ~p).sum())
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0

    episodes, normal_windows = 0, 0
    detected, delays, fault_runs = 0, [], 0
    for run_id, r in m.sort_values("window_index").groupby("run_id"):
        if (r["label"] == "NORMAL").all():
            normal_windows += len(r)
            prev = False
            for v in r["positive"]:
                episodes += int(v and not prev)
                prev = v
        else:
            fault_runs += 1
            after = r[r["fault_active"] == 1]
            hits = after[after["positive"]]
            if len(hits):
                detected += 1
                delays.append((hits["window_index"].iloc[0] - after["window_index"].iloc[0]) * WINDOW_S)

    hours = normal_windows * WINDOW_S / 3600
    return {
        "coverage": round(float(m["assessed"].mean()), 3),
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "f1": round(f1, 3),
        "false_alarms_per_hour": round(episodes / hours, 2) if hours else None,
        "detection_rate": round(detected / fault_runs, 3) if fault_runs else None,
        "mean_delay_s": round(sum(delays) / len(delays), 1) if delays else None,
        "test_windows": int(len(m)),
    }


def per_fault_recall(df: pd.DataFrame, pred: pd.DataFrame) -> dict:
    test = df[(df["role"] == "TEST") & (df["fault_active"] == 1)][["run_id", "window_index", "label"]]
    m = test.merge(pred, on=["run_id", "window_index"], how="left")
    m["positive"] = m["positive"].fillna(False).astype(bool)
    return {label: round(float(g["positive"].mean()), 3) for label, g in m.groupby("label")}
