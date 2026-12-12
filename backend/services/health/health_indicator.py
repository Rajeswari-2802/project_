"""
Prototype health indicator and condition status (Paper 2, Section VII-A).

Health indicator (0-100, labelled PROTOTYPE everywhere):
    H = 100 × clip( 1 − (anomaly_score − 1) / (HEALTH_ZERO_AT − 1), 0, 1 )
An anomaly score of 1 (typical normal behaviour) gives 100. HEALTH_ZERO_AT
gives 0. It is a transparent mapping of the anomaly score, not a measured
remaining life, and must not be presented as one.

Status rules (one window), in order:
    MACHINE_OFF        motor off: nothing to assess
    SENSOR_ERROR       a whole sensor has no usable data, or current is missing
                       (state unknown); kept separate from machine abnormality
    INSUFFICIENT_DATA  baseline for this state is still learning
    NORMAL             fewer than PERSIST_MIN of the last PERSIST_WINDOW windows flagged
                       (a single spike is never enough)
    CRITICAL           persistence full, anomaly >= T_CRITICAL and >= 2 sensors agree
    ABNORMAL           anomaly >= T_ABNORMAL, or >= 2 sensors agree
    WARNING            otherwise (persistent but moderate deviation)
"""

from typing import List, Optional

from services.health import config


def health_indicator(anomaly_score: Optional[float]) -> Optional[float]:
    if anomaly_score is None:
        return None
    h = 1.0 - (anomaly_score - 1.0) / (config.HEALTH_ZERO_AT - 1.0)
    return round(100.0 * min(1.0, max(0.0, h)), 1)


def decide_status(anomaly_score: float, persistence: int, agreeing: List[str]) -> str:
    if persistence < config.PERSIST_MIN:
        return "NORMAL"
    if (persistence >= config.PERSIST_WINDOW and anomaly_score >= config.T_CRITICAL
            and len(agreeing) >= 2):
        return "CRITICAL"
    if anomaly_score >= config.T_ABNORMAL or len(agreeing) >= 2:
        return "ABNORMAL"
    return "WARNING"
