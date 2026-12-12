# Dashboard (Step 7)

The React dashboard shows only what the backend computes. **No value is hardcoded.**
If the backend cannot be reached, each page shows an error instead of made-up numbers.

| Page | Data source | Shows |
|---|---|---|
| Overview | `GET /api/health/overview`, `GET /api/alerts?active_only=true` | Status counts, every machine's condition, state, anomaly score, health indicator, persistence, edge-device connection, open alerts |
| Machine › Condition | `/api/health/machine/{id}/latest`, `/api/telemetry/machine/{id}/status`, `/baseline` | Paper 2 dashboard: operating state, prototype health indicator, anomaly score on the engine's threshold scale, persistence x/5, per-sensor deviation and data quality, baseline learning progress |
| Machine › Trends | `/api/telemetry/machine/{id}?minutes=10` | All 17 features over 10/30/60 min, with the learned baseline mean as a dashed line |
| Machine › Features | `/api/telemetry/machine/{id}/latest` + latest assessment | Latest 17-feature vector, normal value for the current state, z-score |
| Machine › Explanation | latest assessment | Observed / possible causes / suggested inspection (kept separate), z-score of every feature, per-sensor scores |
| Machine › Maintenance | assessment, alerts, baseline, recordings | Recommended action, acknowledge/resolve alerts, baseline status and reset, labelled recording start/stop |
| Machine › History | `/api/health/machine/{id}/history` | Anomaly score and health indicator over 10 min – 24 h, recent assessments |
| Alerts | `/api/alerts` | Open/all alerts with evidence, acknowledge/resolve |
| Sensors | overview + `/api/sensors` | Live data quality per sensor, registered sensors |
| Recordings | `/api/recordings` | All labelled sessions; windows counted as DEMO vs REAL |

New backend endpoints used by the dashboard:
- `GET /api/telemetry/spec` now also returns `definitions` (label, unit, domain, valid range) and `sensors` per modality, from `feature_spec.py`.
- `GET /api/health/config` returns the engine's provisional thresholds from `services/health/config.py`.

The DEMO DATA / REAL DATA badge comes from the `mode` of the latest message. DEMO values prove the software works; they are never experimental results.

Roles: operators can acknowledge alerts; technicians and admins can also resolve alerts, reset baselines and record sessions (enforced by the backend).
