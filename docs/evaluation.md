# SUMA-TEX evaluation: from recordings to Paper 2, Table I

## Commands (run in `backend/`, with the venv active)

| Goal | Command |
|---|---|
| Make a synthetic test dataset (DEMO) | `python -m ml.datasets.make_synthetic_runs` |
| Export real labelled recordings | `python -m ml.datasets.export_recordings` |
| Table I + modality ablation | `python -m ml.evaluation.evaluate --data <file.csv>` |
| Fault-category classifier | `python -m ml.training.train_fault_classifier --data <file.csv>` |

Outputs go to `backend/ml/results/` (`table1.md`, `ablation.md`, `metrics.json`, `models/`). This folder is not committed, because results must be regenerated from data.
Anything computed from DEMO data is stamped **SYNTHETIC: not experimental results**.

## Methods compared (Table I)
All methods share one decision rule (flag at score ≥ 3, alarm when 3 of the last 5 windows are flagged), so only the *scoring* differs:

1. **Fixed global threshold:** one mean/std per feature from all machines pooled; score = max |z|.
2. **Machine baseline:** this machine's mean/std, all states pooled, no adaptation; score = max per-sensor RMS z.
3. **One-class ML:** Isolation Forest per machine on commissioning data.
4. **Proposed framework:** the real engine (state-aware baselines, stable-state flagging, bounded adaptation), replayed window by window.

Metrics: coverage, window-level precision/recall/F1, false alarms per hour on NORMAL runs, fault runs detected, mean detection delay. Splits are **by run**. Each TEST run starts from the baseline learned on that machine's COMMISSIONING run. The classifier is tested **leave-one-machine-out**.

## Protocol for collecting real data on the test rig
Safety first: the SCT-013 clamps around a live conductor. Do the mains wiring only with a lab supervisor or a qualified electrician. Add faults only with the motor **switched off**.

1. Register the rig as a machine and its ESP32 as a device; the ESP32 sends payload v1 with `"mode": "REAL"`.
2. **Commissioning:** start a recording with label `NORMAL` and run for **≥ 10 minutes** covering every state the rig has (idle, normal, high load). Stop the recording.
3. **Normal test runs:** at least 2 more `NORMAL` recordings of about 5 minutes each, on different occasions (e.g. after a restart).
4. **Fault runs:** for each fault you can create **safely**, do one or more recordings of about 5 minutes each:
   - `IMBALANCE`: small mass (clip, tape, a few grams) on one fan blade or pulley.
   - `LOOSENESS`: loosen one or two mounting screws slightly.
   - `MISALIGNMENT`: shim one motor foot (only if the rig allows it safely).
   - `BELT_PULLEY`: slacken the belt tension (belt-driven rigs).
   - `BEARING`: only with a deliberately damaged spare bearing; never damage a working one.
   - Use `severity` to record what you did (e.g. "5 g on blade 2") and `notes` for anything unusual.
5. Remove the fault, and record a short `NORMAL` run again to confirm the rig is back to normal.
6. Export, then evaluate:
   ```
   python -m ml.datasets.export_recordings
   python -m ml.evaluation.evaluate --data ml/datasets/recordings_YYYYMMDD_HHMM.csv
   ```
7. Put the numbers from `table1.md` / `ablation.md` into the paper, and state the rig, the faults, the run counts and durations.

Recording API (technician or admin): `POST /api/recordings/start {"machine_id", "label", "severity", "notes"}`, `POST /api/recordings/{id}/stop`, `GET /api/recordings`. The dashboard will get buttons for this in Step 7.

## What the synthetic run showed (software check only)
On 6 synthetic machines (48 runs), the framework detected every synthetic fault run with precision 0.999 and about 1 false alarm per hour on normal runs. The fixed global threshold caused 16 false alarms per hour.
Two design fixes came out of this evaluation:
- **Bounded adaptation**, which stops slow faults being learned away.
- **Stable-state flagging**, which removed false alarms at load changes.

These are **design checks on invented data, not results**.
