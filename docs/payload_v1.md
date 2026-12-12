# SUMA-TEX ESP32 → Backend payload, version 1.0

This is the contract between the ESP32-S3 firmware and the backend.
**Field names, the 17 feature names and their units must match exactly.**
The single source of truth for the features is `backend/services/features/feature_spec.py`
(also served live at `GET /api/telemetry/spec`).

## Request

```
POST http://<backend-ip>:8000/api/telemetry
Content-Type: application/json
X-Device-Key: <device key>
```

- One message per observation window (proposed: every **2 s**).
- The device key is issued once when the device is registered (`POST /api/devices` or `python seed_devices.py`). Store it in the firmware config, never in Git.

## Body

```json
{
  "schema_version": "1.0",
  "device_id": "ESP32-LOOM-001",
  "machine_id": "LOOM-001",
  "seq": 10452,
  "window_start": "2026-12-12T10:30:00.000Z",
  "window_end":   "2026-12-12T10:30:02.000Z",
  "mode": "REAL",
  "firmware_version": "0.1.0",
  "features": {
    "vibration_rms": 0.31, "vibration_peak": 0.98, "crest_factor": 3.16,
    "vibration_kurtosis": 3.1, "dominant_frequency": 24.0, "vibration_spectral_energy": 24.6,
    "acoustic_rms": 0.07, "zcr": 0.12, "mfcc_1": -195.0, "mfcc_2": 48.0, "mfcc_3": -10.0,
    "acoustic_spectral_energy": 1.25,
    "temperature": 40.2, "temperature_rate": 0.05,
    "current_rms": 4.1, "current_peak": 5.8, "current_variation": 0.12
  },
  "quality": { "vibration": "OK", "acoustic": "OK", "temperature": "OK", "current": "OK" }
}
```
(Values above are illustrative only.)

| Field | Type | Rule |
|---|---|---|
| `schema_version` | string | Must be `"1.0"` |
| `device_id` | string | As registered; device may only report for its own `machine_id` |
| `seq` | integer ≥ 0 | +1 per message. Store in NVS if possible; on reboot it may restart at 0 |
| `window_start`, `window_end` | ISO-8601 UTC | From NTP time. Rejected if more than 5 min in the future |
| `mode` | `"REAL"` or `"DEMO"` | Firmware always sends `REAL`; simulator sends `DEMO` |
| `features` | object | Only the 17 names below. Unknown name → **422** (catches typos) |
| `quality` | object | Per sensor: `OK`, `MISSING`, `ERROR` or `DISCONNECTED` |

### When a sensor fails
- Send its features as `null` (or leave them out) **and** set its `quality` to `ERROR`/`DISCONNECTED`.
- **Never send 0 for a missing value.** 0 is a valid reading and would hide the fault.

## The 17 features (spec v1.0)

| # | Name | Sensor | Unit |
|---|---|---|---|
| 1 | vibration_rms | MPU6050 | g |
| 2 | vibration_peak | MPU6050 | g |
| 3 | crest_factor | MPU6050 | – |
| 4 | vibration_kurtosis | MPU6050 | – |
| 5 | dominant_frequency | MPU6050 | Hz |
| 6 | vibration_spectral_energy | MPU6050 | – |
| 7 | acoustic_rms | MAX9814 | V |
| 8 | zcr | MAX9814 | – |
| 9 | mfcc_1 | MAX9814 | – |
| 10 | mfcc_2 | MAX9814 | – |
| 11 | mfcc_3 | MAX9814 | – |
| 12 | acoustic_spectral_energy | MAX9814 | – |
| 13 | temperature | DS18B20 | °C |
| 14 | temperature_rate | DS18B20 | °C/min |
| 15 | current_rms | SCT-013-000 | A |
| 16 | current_peak | SCT-013-000 | A |
| 17 | current_variation | SCT-013-000 | A |

## Responses

| Code | Meaning | Firmware action |
|---|---|---|
| 201 `{"status":"stored", ...}` | Saved. Includes `quality_status`, `missing_features`, `invalid_features` | Remove from buffer |
| 200 `{"status":"duplicate"}` | Already received (a retry) | Remove from buffer |
| 401 | Unknown device or wrong key | Stop; check config |
| 403 | Device disabled, or wrong `machine_id` | Stop; check config |
| 422 | Bad message (unknown feature, clock wrong, bad format) | Log and drop; resending will not help |
| no response / 5xx | Backend or Wi-Fi down | Keep in ring buffer, retry later, oldest first |

## Connection status shown on the dashboard
`GET /api/telemetry/machine/{id}/status`: `ONLINE` (last message ≤ 10 s ago), `DATA_DELAYED` (≤ 60 s), `OFFLINE`, `NEVER_CONNECTED`, `NO_DEVICE`. Sensor health comes from the latest `quality`. These are kept separate from machine abnormality.
