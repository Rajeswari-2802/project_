"""
Machine-specific baseline: learning and controlled adaptation (Paper 2, Section IV).

Learning (status LEARNING)
    Collect normal windows for one machine in one state and compute each
    feature's mean and variance with Welford's method (exact, one pass,
    numerically stable). Scoring starts once MIN_BASELINE_SAMPLES windows
    have been learned; the baseline then becomes READY, version 1.

Controlled adaptation (status READY)
    Machines change slowly (belts bed in, seasons change), so the baseline
    may follow slow drift, but only when it is safe:
      - the operating state is stable (not a transition),
      - the window looks clearly normal (anomaly score <= ADAPT_MAX_ANOMALY),
      - no alert is open for the machine (baseline frozen during alerts),
      - each individual value is not an outlier (|z| <= OUTLIER_Z).
    Updates use an exponentially weighted mean/variance with a small rate
    ADAPT_ALPHA. A new baseline version is saved every SNAPSHOT_EVERY adaptations.

Bounded adaptation (why it matters)
    A slow fault (e.g. a bearing wearing over hours) changes each window only
    a tiny bit, so every window looks "clearly normal" and an unbounded
    baseline would follow it forever: the fault is learned away. So when the
    baseline first becomes READY its statistics are kept as the reference
    (ref_mean, ref_var). Adaptation may move the mean at most ADAPT_MAX_SHIFT
    reference standard deviations away from ref_mean, and the variance only
    within ADAPT_VAR_RANGE of ref_var. Any larger change keeps producing high
    z-scores until a person confirms it (e.g. after maintenance) by resetting
    the baseline.
"""

import math
from typing import Dict, Optional

from services.health import config


def feature_std(stat: dict) -> float:
    return math.sqrt(max(stat.get("var", 0.0), 0.0))


def z_score(value: float, stat: dict) -> float:
    mean = stat["mean"]
    eps = config.EPS_ABS + config.EPS_REL * abs(mean)
    return (value - mean) / (feature_std(stat) + eps)


def learn(stats: Dict[str, dict], features: Dict[str, Optional[float]]) -> int:
    """Welford update with every usable value. Returns how many features were learned."""
    learned = 0
    for name, x in features.items():
        if x is None:
            continue
        s = stats.get(name) or {"n": 0, "mean": 0.0, "m2": 0.0, "var": 0.0}
        # After a few samples, refuse values that are wildly out of line (spikes, glitches).
        if s["n"] >= 10 and abs(z_score(x, s)) > config.OUTLIER_Z:
            continue
        n = s["n"] + 1
        delta = x - s["mean"]
        mean = s["mean"] + delta / n
        m2 = s["m2"] + delta * (x - mean)
        stats[name] = {"n": n, "mean": mean, "m2": m2, "var": m2 / (n - 1) if n > 1 else 0.0}
        learned += 1
    return learned


def adapt(stats: Dict[str, dict], features: Dict[str, Optional[float]]) -> int:
    """Slow exponentially weighted update. Returns how many features were updated."""
    a = config.ADAPT_ALPHA
    updated = 0
    for name, x in features.items():
        s = stats.get(name)
        if x is None or s is None:
            continue
        if abs(z_score(x, s)) > config.OUTLIER_Z:
            continue
        diff = x - s["mean"]
        mean = s["mean"] + a * diff
        var = (1 - a) * (s["var"] + a * diff * diff)

        # Bound the total drift relative to the commissioning reference.
        ref_mean, ref_var = s.get("ref_mean", s["mean"]), s.get("ref_var", s["var"])
        max_shift = config.ADAPT_MAX_SHIFT * math.sqrt(max(ref_var, 0.0))
        mean = min(max(mean, ref_mean - max_shift), ref_mean + max_shift)
        lo, hi = config.ADAPT_VAR_RANGE
        var = min(max(var, lo * ref_var), hi * ref_var)

        s["mean"], s["var"], s["n"] = mean, var, s["n"] + 1
        updated += 1
    return updated


def freeze_reference(stats: Dict[str, dict]) -> None:
    """Called once when the baseline becomes READY: remember the commissioning statistics."""
    for s in stats.values():
        s["ref_mean"], s["ref_var"] = s["mean"], s["var"]


def usable_for_scoring(stat: Optional[dict], needed: int) -> bool:
    """A feature is scored only once it has at least half the required samples."""
    return stat is not None and stat["n"] >= max(2, needed // 2)
