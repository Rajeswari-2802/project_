# SUMA-TEX intelligence layer: method (engine `baseline-z-1.0`)

This document describes exactly what the software does, so the Paper 2
"Proposed Method" section and the code say the same thing. Code:
`backend/services/health/` and `backend/services/maintenance/`.
All thresholds are in `backend/services/health/config.py` and are
**provisional**: they must be calibrated on real recordings (Paper 2, Section IX).

## Pipeline (Paper 2, Fig. 2)

```
17-feature window ─► data-quality checks ─► operating state ─► machine baseline (per state)
   (Step 4)            (null, never 0)        IDLE/RUN/HIGH_LOAD   LEARNING → READY v1 → bounded adaptation
                                                                        │
     alert (cooldown, escalation) ◄─ status + health + explanation ◄─ z-scores + per-sensor fusion + persistence
```

## 1. Data quality (Section III-A)
Missing, non-finite or physically impossible values (outside sensor datasheet limits) become `null` and are listed.
If a whole sensor has no usable value the window is `SENSOR_ERROR`, a **monitoring** problem kept separate from machine condition.

## 2. Operating state (Section III-B)
From motor current RMS `I`: `OFF` (I < 0.2 A), `IDLE` (< 1.5 A), `HIGH_LOAD` (≥ 4.8 A), otherwise `RUN`.
A state is *stable* when the last 3 windows share it. Each state has its own baseline, so a high-load window is never compared with a normal-run baseline.

## 3. Machine baseline (Section IV-A)
For machine *m*, state *s* and feature *f*: mean μ and variance σ², learned with Welford's algorithm from stable windows only, rejecting values with |z| > 4 after the first 10 samples.
The baseline becomes READY (version 1) after 20 (IDLE), 60 (RUN) or 30 (HIGH_LOAD) windows. Until then the status is `INSUFFICIENT_DATA`.

## 4. Deviation (Section IV-B)
```
z_f = (x_f − μ_f) / (σ_f + ε_f),   ε_f = 10⁻⁶ + 0.02·|μ_f|
```
ε stops nearly constant features from producing huge z for tiny changes.

## 5. Fusion (Section V)
- Feature level: `feature_score = sqrt(mean_f z_f²)` over all scored features.
- Evidence level: per sensor `S_m = sqrt(mean_{f∈m} z_f²)`; **anomaly score `A = max_m S_m`**; sensors with `S_m ≥ 3` are *agreeing*.
- Using max means a fault visible on one sensor only (e.g. unsteady current) is not diluted by three healthy sensors. Agreement between sensors raises severity.

## 6. Persistence and status (Section VII-A)
A window is *flagged* when `A ≥ 3.0` **and its operating state is stable**. Persistence `P` = flagged windows among the last 5.
Windows at a load change are still scored and stored, but cannot raise an alarm. Without this rule, high-load windows whose current dipped just below the state boundary were compared with the RUN baseline. On the synthetic evaluation set those boundary windows caused all of the false alarms on normal runs.

| Status | Rule |
|---|---|
| NORMAL | P < 3 (a single spike never raises a warning) |
| WARNING | P ≥ 3 and A < 4.5 and fewer than 2 sensors agree |
| ABNORMAL | P ≥ 3 and (A ≥ 4.5 or ≥ 2 sensors agree) |
| CRITICAL | P = 5 and A ≥ 7 and ≥ 2 sensors agree |
| SENSOR_ERROR / INSUFFICIENT_DATA / MACHINE_OFF | see above |

**Prototype health indicator:** `H = 100 · clip(1 − (A − 1)/(8 − 1), 0, 1)`. A transparent mapping of the anomaly score. It is **not** remaining useful life and is labelled "prototype" in the API.

## 7. Controlled, bounded adaptation (Section IV-C)
The baseline is updated with an exponentially weighted mean/variance (α = 0.01) only if **all** hold: state stable, status NORMAL, all sensors OK, `A ≤ 2`, and no open condition alert (baseline frozen during alerts).
**Bound:** relative to the commissioning baseline (version 1), the mean may move at most 1 σ_ref and the variance only between 0.5× and 2×.
Without the bound, a slow fault is learned away. In testing, an unbounded baseline never warned on a 20-minute drift; the bounded one warns at 29 % of the drift and reaches CRITICAL at 55 %.
A new version is saved every 300 adaptations. After maintenance a person resets the baseline (`POST /api/health/machine/{id}/baseline/reset`).

## 8. Explanation (Section VII-B)
Top 3 features by |z|, then three separate lists:
- **observed:** measured facts, e.g. "Current Variation is 26.5σ above this machine's normal RUN baseline (0.492 A vs normal 0.12 A)".
- **possible_causes:** hedged text from the expected trends in Paper 1 Table IV ("may come from …").
- **suggested_inspection:** what to check.

It always ends with a note that this is not a confirmed diagnosis.

## 9. Alerts
Raised only on WARNING/ABNORMAL/CRITICAL (already persistent), or on SENSOR_ERROR in ≥ 3 of 5 windows.
One open alert per machine: a worse status **escalates** it rather than creating a new one. There is a 10-minute cooldown after resolution.

## 10. Traceability record (Section VIII)
Each window stores machine ID, timestamp, DEMO/REAL mode, operating state, engine version, baseline version, all z-scores, per-sensor scores, anomaly score, health indicator, persistence, top features, explanation and missing-data flags (`condition_assessments` table).

## Evaluation tooling (Paper 2, Table I)
- `python -m ml.evaluation.evaluate --data <dataset.csv>` compares a fixed global threshold, a machine baseline (no state, no adaptation), one-class ML (Isolation Forest) and this framework (replayed through the real engine), plus a modality ablation. See `docs/evaluation.md`.

## Verified behaviour (synthetic DEMO data, automated tests)
- 36 min of healthy data with IDLE/RUN/HIGH_LOAD cycling: 956 NORMAL windows, **0 alerts**.
- A single-window spike: NORMAL, no alert.
- A high-load period after a RUN baseline: no false alarm; the HIGH_LOAD baseline is learned.
- A temperature probe disconnect: SENSOR_ERROR, not machine abnormality.
- Unsteady current: ABNORMAL within 3 windows, explained as current variation.
- A slow bearing-like drift: WARNING → ABNORMAL → CRITICAL, one escalated alert, baseline not contaminated.

**Limitation:** these results use synthetic data, which shows the software works as designed. They are **not** experimental results and must not be reported as such in the paper. Table I and Table II need real recordings from the loom.
