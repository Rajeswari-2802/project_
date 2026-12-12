"""
Fill Paper 2, Table I (method comparison) and the modality ablation.

    python -m ml.evaluation.evaluate --data ml/datasets/synthetic_runs.csv
    python -m ml.evaluation.evaluate --data ml/datasets/recordings_20261220_1530.csv
    python -m ml.evaluation.evaluate --data ... --no-ablation     # faster

Writes ml/results/table1.md, ml/results/ablation.md and ml/results/metrics.json.
The engine runs on a throwaway database: your real sumatex.db is never touched.

If the dataset is DEMO (synthetic), every output is stamped SYNTHETIC, because
those numbers show the software works, not how the machine behaves.
"""

import os
import tempfile

# Use a throwaway database for the replay (set before any backend import).
os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(
    tempfile.mkdtemp(prefix="sumatex_eval_"), "eval.db").replace("\\", "/")

import argparse
import json
import time
from datetime import datetime
from pathlib import Path

from ml.datasets.schema import dataset_mode, load_dataset
from ml.evaluation import methods, metrics
from ml.evaluation.replay import replay_framework
from services.features.feature_spec import FEATURE_SPEC_VERSION, MODALITIES
from services.health import config

RESULTS = Path(__file__).resolve().parent.parent / "results"

METHOD_NAMES = {
    "fixed_threshold": "Fixed global threshold",
    "machine_baseline": "Machine baseline (no state, no adaptation)",
    "one_class_ml": "One-class ML (Isolation Forest per machine)",
    "full_framework": "Proposed framework (state-aware, bounded adaptation)",
}


def banner(mode: str) -> str:
    if mode == "REAL":
        return "Dataset: REAL hardware recordings."
    return ("> **SYNTHETIC DATA (mode = %s). These numbers only show that the software works as "
            "designed. They are NOT experimental results and must not be reported as such.**" % mode)


def table(rows, cols, headers) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    for r in rows:
        lines.append("| " + " | ".join("–" if r.get(c) is None else str(r.get(c)) for c in cols) + " |")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description="SUMA-TEX Table I evaluation")
    ap.add_argument("--data", required=True)
    ap.add_argument("--no-ablation", action="store_true")
    ap.add_argument("--out", type=Path, default=RESULTS)
    a = ap.parse_args()

    df = load_dataset(a.data)
    mode = dataset_mode(df)
    runs = df.groupby("run_id")["label"].first()
    print(f"Dataset {a.data}: {len(df)} windows, {df['machine_id'].nunique()} machines, "
          f"{len(runs)} runs, mode={mode}")
    print(f"  TEST runs by label: {runs[df.groupby('run_id')['role'].first() == 'TEST'].value_counts().to_dict()}")

    results, per_fault = {}, {}
    for key, fn in [("fixed_threshold", methods.fixed_threshold),
                    ("machine_baseline", methods.machine_baseline),
                    ("one_class_ml", methods.one_class_ml),
                    ("full_framework", replay_framework)]:
        t = time.time()
        pred = fn(df)
        results[key] = metrics.compute(df, pred)
        per_fault[key] = metrics.per_fault_recall(df, pred)
        print(f"  {METHOD_NAMES[key]:<55} F1={results[key]['f1']:.3f}  "
              f"FA/h={results[key]['false_alarms_per_hour']}  ({time.time() - t:.0f} s)")

    ablation = []
    if not a.no_ablation:
        subsets = [[m] for m in MODALITIES] + [[x for x in MODALITIES if x != m] for m in MODALITIES] + [MODALITIES]
        for sub in subsets:
            t = time.time()
            r = metrics.compute(df, replay_framework(df, scored_modalities=sub))
            name = " + ".join(sub) if len(sub) < len(MODALITIES) else "all four (proposed)"
            if len(sub) == len(MODALITIES) - 1:
                name = "all except " + [m for m in MODALITIES if m not in sub][0]
            ablation.append({"sensors": name, **r})
            print(f"  ablation {name:<32} F1={r['f1']:.3f}  ({time.time() - t:.0f} s)")

    a.out.mkdir(parents=True, exist_ok=True)
    cols = ["coverage", "precision", "recall", "f1", "false_alarms_per_hour", "detection_rate", "mean_delay_s"]
    heads = ["Coverage", "Precision", "Recall", "F1", "False alarms / h", "Fault runs detected", "Mean delay (s)"]
    settings = (f"Engine `{config.ENGINE_VERSION}`, feature spec v{FEATURE_SPEC_VERSION}. Shared decision rule: "
                f"flag at score ≥ {config.T_WARN}, alarm when ≥ {config.PERSIST_MIN} of the last "
                f"{config.PERSIST_WINDOW} windows are flagged. Splits are by run; each TEST run starts "
                f"from the baseline learned on that machine's COMMISSIONING run.")

    t1 = [f"# Table I: method comparison ({datetime.now():%Y-%m-%d %H:%M})", "", banner(mode), "",
          f"Data: `{a.data}`. {settings}", "",
          table([{"method": METHOD_NAMES[k], **v} for k, v in results.items()],
                ["method"] + cols, ["Method"] + heads), "",
          "## Recall per fault type", "",
          table([{"method": METHOD_NAMES[k], **v} for k, v in per_fault.items()],
                ["method"] + sorted({f for v in per_fault.values() for f in v}),
                ["Method"] + sorted({f for v in per_fault.values() for f in v})), "",
          "One-class ML is the only method that fills missing values (with the commissioning median); "
          "all others skip them."]
    (a.out / "table1.md").write_text("\n".join(t1), encoding="utf-8")

    if ablation:
        ab = [f"# Modality ablation, proposed framework ({datetime.now():%Y-%m-%d %H:%M})", "", banner(mode), "",
              "Operating state always comes from current RMS; only the scored sensors change.", "",
              table(ablation, ["sensors"] + cols, ["Scored sensors"] + heads)]
        (a.out / "ablation.md").write_text("\n".join(ab), encoding="utf-8")

    (a.out / "metrics.json").write_text(json.dumps({
        "dataset": a.data, "mode": mode, "generated": datetime.now().isoformat(),
        "engine_version": config.ENGINE_VERSION, "feature_spec_version": FEATURE_SPEC_VERSION,
        "methods": results, "per_fault_recall": per_fault, "ablation": ablation,
    }, indent=2), encoding="utf-8")
    print(f"\nWrote {a.out / 'table1.md'}" + (f", {a.out / 'ablation.md'}" if ablation else "")
          + f" and {a.out / 'metrics.json'}")


if __name__ == "__main__":
    main()
