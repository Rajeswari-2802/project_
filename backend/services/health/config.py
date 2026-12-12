"""
Settings for the SUMA-TEX intelligence layer (Paper 2).

IMPORTANT: every threshold below is a PROVISIONAL starting value chosen for
the DEMO simulator. Paper 2 (Section IX) requires them to be calibrated on
real normal and fault recordings before any result is reported. They live
in one file so they can be tuned without touching the algorithm.
"""

ENGINE_VERSION = "baseline-z-1.0"   # stored with every assessment (Paper 2, Section VIII)

# ---------------- Operating state (Section III-B) ----------------
# Decided from motor current RMS, because current follows motor load directly.
# Calibrate per loom from its nameplate and a few minutes of real data.
OFF_MAX_CURRENT_A = 0.2          # below: motor off
IDLE_MAX_CURRENT_A = 1.5         # below: powered but not weaving
HIGH_LOAD_MIN_CURRENT_A = 4.8    # at or above: high load
STATES = ["OFF", "IDLE", "RUN", "HIGH_LOAD"]
ASSESSED_STATES = ["IDLE", "RUN", "HIGH_LOAD"]   # each gets its own baseline
STABLE_WINDOWS = 3               # state must repeat this many windows to count as stable

# ---------------- Machine baseline (Section IV) ----------------
# Windows needed per state before scoring starts. At 2 s per window:
# 60 windows = 2 minutes of RUN data.
MIN_BASELINE_SAMPLES = {"IDLE": 20, "RUN": 60, "HIGH_LOAD": 30}
OUTLIER_Z = 4.0                  # values this far out are never learned
ADAPT_ALPHA = 0.01               # slow adaptation: about 1 % weight per new window
ADAPT_MAX_ANOMALY = 2.0          # adapt only on windows that look clearly normal
ADAPT_MAX_SHIFT = 1.0            # BOUNDED adaptation: a mean may drift at most 1 σ away from
                                 # the commissioning (version 1) baseline, and the variance may
                                 # only change between 0.5x and 2x. Without this bound a slow
                                 # fault would be "learned away" as normal.
ADAPT_VAR_RANGE = (0.5, 2.0)
SNAPSHOT_EVERY = 300             # save a new baseline version after this many adaptations
EPS_ABS = 1e-6                   # z = (x - mean) / (std + eps)
EPS_REL = 0.02                   # eps also includes 2 % of |mean|, so a near-constant
                                 # feature cannot produce huge z for tiny changes

# ---------------- Scoring and status (Sections V, VII) ----------------
# Sensors whose features are scored. Normally all four. The evaluation script
# changes this for the modality ablation study (Paper 2, Table I). The operating
# state is always taken from current RMS, even when current is not scored.
SCORED_MODALITIES = ["vibration", "acoustic", "temperature", "current"]
MODALITY_FLAG = 3.0              # a sensor "agrees" there is a deviation above this
T_WARN = 3.0                     # a window is "flagged" at or above this anomaly score
T_ABNORMAL = 4.5
T_CRITICAL = 7.0
PERSIST_WINDOW = 5               # look at the last 5 windows ...
PERSIST_MIN = 3                  # ... at least 3 must be flagged before any warning
HEALTH_ZERO_AT = 8.0             # health indicator reaches 0 at this anomaly score

# ---------------- Alerts ----------------
ALERT_COOLDOWN_MIN = 10          # no repeat alert for the same machine within 10 min
                                 # unless the severity goes up (escalation)
SEVERITY_FOR_STATUS = {"WARNING": "MEDIUM", "ABNORMAL": "HIGH", "CRITICAL": "CRITICAL", "SENSOR_ERROR": "LOW"}
