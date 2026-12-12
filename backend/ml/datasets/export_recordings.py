"""
Export labelled recordings from the database into a dataset CSV.

    python -m ml.datasets.export_recordings                  # REAL data only
    python -m ml.datasets.export_recordings --include-demo   # also simulator data
    python -m ml.datasets.export_recordings --out my_data.csv

For each machine, its FIRST stopped NORMAL recording becomes the COMMISSIONING
run (used to learn the baseline); every other recording becomes a TEST run.
Record at least ~10 minutes of NORMAL operation first, covering idle, normal
run and high load if the machine has them.
"""

import argparse
import csv
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from database.connection import SessionLocal
from database.tables import create_all_tables
from ml.datasets.schema import COLUMNS
from models.feature_record import FeatureRecord
from models.recording import Recording
from services.features.feature_spec import FEATURE_NAMES

DEFAULT_OUT = Path(__file__).with_name(f"recordings_{datetime.now():%Y%m%d_%H%M}.csv")


def export(out: Path, include_demo: bool) -> None:
    create_all_tables()
    db = SessionLocal()
    rows, summary = [], defaultdict(lambda: defaultdict(int))
    try:
        recs = (db.query(Recording).filter(Recording.ended_at.isnot(None))
                .order_by(Recording.machine_id, Recording.started_at).all())
        commissioned = set()
        for r in recs:
            q = (db.query(FeatureRecord)
                 .filter(FeatureRecord.machine_id == r.machine_id,
                         FeatureRecord.window_end >= r.started_at,
                         FeatureRecord.window_end <= r.ended_at)
                 .order_by(FeatureRecord.window_end))
            if not include_demo:
                q = q.filter(FeatureRecord.mode == "REAL")
            windows = q.all()
            if not windows:
                continue

            if r.label == "NORMAL" and r.machine_id not in commissioned:
                role = "COMMISSIONING"
                commissioned.add(r.machine_id)
            else:
                role = "TEST"

            for i, w in enumerate(windows):
                row = {
                    "run_id": f"REC-{r.id}", "machine_id": r.machine_id, "label": r.label,
                    "role": role, "mode": w.mode, "window_index": i,
                    "window_end": w.window_end.isoformat(), "fault_active": int(r.label != "NORMAL"),
                    "quality_status": w.quality_status,
                }
                row.update({f: w.features.get(f) for f in FEATURE_NAMES})
                rows.append(row)
            summary[r.machine_id][f"{role}:{r.label}"] += len(windows)
    finally:
        db.close()

    if not rows:
        raise SystemExit("No windows found inside stopped recordings. "
                         "Start/stop recordings while the device is sending (add --include-demo for simulator data).")

    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        w.writeheader()
        for row in rows:
            w.writerow({k: ("" if v is None else v) for k, v in row.items()})

    print(f"Wrote {len(rows)} windows to {out}")
    for machine, counts in summary.items():
        print(f"  {machine}: " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    no_comm = sorted(set(summary) - commissioned)
    if no_comm:
        print(f"  WARNING: no NORMAL recording for {no_comm}; the evaluation needs one per machine.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Export labelled recordings to a dataset CSV")
    p.add_argument("--out", type=Path, default=DEFAULT_OUT)
    p.add_argument("--include-demo", action="store_true", help="include simulator (DEMO) windows")
    a = p.parse_args()
    export(a.out, a.include_demo)
