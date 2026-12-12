"""
Feature deviation and multimodal fusion (Paper 2, Sections IV-B and V).

For every usable feature f:
    z_f = (x_f - μ_f) / (σ_f + ε_f)        ε_f = EPS_ABS + EPS_REL·|μ_f|

Feature-level fusion (all features together):
    feature_score = sqrt( mean over f of z_f² )

Evidence-level fusion (one score per sensor, then combine):
    modality_score_m = sqrt( mean over features of sensor m of z_f² )
    anomaly_score    = max over sensors of modality_score_m
    agreeing         = sensors with modality_score_m >= MODALITY_FLAG

Why max for the final score: a fault often shows on one sensor first
(e.g. unsteady current). Averaging it with three healthy sensors would hide
it. The number of agreeing sensors is reported separately and raises the
severity when two or more sensors agree.

For normal data each z is roughly standard normal, so each modality score
is around 1.
"""

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from services.features.feature_spec import FEATURES_BY_MODALITY, MODALITIES
from services.health import config
from services.health.baseline import usable_for_scoring, z_score


@dataclass
class Deviation:
    z: Dict[str, Optional[float]]                 # every feature; None if not scored
    modality_scores: Dict[str, Optional[float]]   # None if the sensor had no scored feature
    feature_score: Optional[float]
    anomaly_score: Optional[float]
    agreeing: List[str] = field(default_factory=list)


def _rms(values: List[float]) -> Optional[float]:
    return math.sqrt(sum(v * v for v in values) / len(values)) if values else None


def compute_deviation(features: Dict[str, Optional[float]], stats: Dict[str, dict], needed: int) -> Deviation:
    scored_names = {n for m in config.SCORED_MODALITIES for n in FEATURES_BY_MODALITY[m]}
    z: Dict[str, Optional[float]] = {}
    for name, x in features.items():
        stat = stats.get(name)
        ok = x is not None and name in scored_names and usable_for_scoring(stat, needed)
        z[name] = z_score(x, stat) if ok else None

    modality_scores = {
        m: (_rms([z[n] for n in FEATURES_BY_MODALITY[m] if z.get(n) is not None])
            if m in config.SCORED_MODALITIES else None)
        for m in MODALITIES
    }
    scored = [v for v in z.values() if v is not None]
    present = [v for v in modality_scores.values() if v is not None]

    return Deviation(
        z=z,
        modality_scores=modality_scores,
        feature_score=_rms(scored),
        anomaly_score=max(present) if present else None,
        agreeing=[m for m, v in modality_scores.items() if v is not None and v >= config.MODALITY_FLAG],
    )
