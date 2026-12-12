"""
Comparison methods for Paper 2, Table I.

To compare fairly, every method uses the SAME decision rule after scoring:
a window is flagged when its score >= T_WARN, and an alarm is raised only
when at least PERSIST_MIN of the last PERSIST_WINDOW windows are flagged.
Only the way the score is computed differs:

  fixed_threshold   one global mean/std per feature from ALL machines' commissioning
                    data pooled (like fixed alarm limits); score = max |z| over features
  machine_baseline  mean/std per feature from THIS machine's commissioning data,
                    all operating states pooled, no adaptation;
                    score = max per-sensor RMS z (same fusion as the framework)
  one_class_ml      Isolation Forest per machine trained on its commissioning data;
                    score = anomaly score scaled so the 99th percentile of training = T_WARN
  full_framework    the real engine (state-aware, bounded adaptation): see replay.py
"""

from collections import deque

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from services.features.feature_spec import FEATURE_NAMES, FEATURES_BY_MODALITY
from services.health import config


def _persist(scores) -> list:
    """Apply the shared flag + persistence rule to a run's scores (in window order)."""
    window, out = deque(maxlen=config.PERSIST_WINDOW), []
    for s in scores:
        window.append(s is not None and not np.isnan(s) and s >= config.T_WARN)
        out.append(sum(window) >= config.PERSIST_MIN)
    return out


def _stats(frame: pd.DataFrame):
    mean = frame[FEATURE_NAMES].mean()
    std = frame[FEATURE_NAMES].std().fillna(0.0)
    eps = config.EPS_ABS + config.EPS_REL * mean.abs()
    return mean.to_numpy(), (std + eps).to_numpy()


def _z(frame: pd.DataFrame, mean, scale) -> np.ndarray:
    """z-scores for all windows at once; missing values stay NaN (they are skipped, never filled)."""
    return (frame[FEATURE_NAMES].to_numpy(dtype=float) - mean) / scale


def _max_abs(z: np.ndarray) -> np.ndarray:
    with np.errstate(all="ignore"):
        return np.where(np.isnan(z).all(axis=1), np.nan, np.nanmax(np.abs(np.nan_to_num(z, nan=0.0)), axis=1))


def _max_modality_rms(z: np.ndarray) -> np.ndarray:
    idx = {n: i for i, n in enumerate(FEATURE_NAMES)}
    cols = []
    for m in config.SCORED_MODALITIES:
        sub = z[:, [idx[n] for n in FEATURES_BY_MODALITY[m]]]
        with np.errstate(all="ignore"):
            cols.append(np.sqrt(np.nanmean(sub ** 2, axis=1)))
    with np.errstate(all="ignore"):
        return np.nanmax(np.vstack(cols), axis=0)


def _run_level(df_test: pd.DataFrame, score_frame) -> pd.DataFrame:
    out = []
    for run_id, rdf in df_test.groupby("run_id", sort=True):
        for idx, pos in zip(rdf["window_index"], _persist(score_frame(rdf))):
            out.append({"run_id": run_id, "window_index": idx, "positive": pos, "assessed": True})
    return pd.DataFrame(out)


def fixed_threshold(df: pd.DataFrame) -> pd.DataFrame:
    mean, scale = _stats(df[df["role"] == "COMMISSIONING"])
    return _run_level(df[df["role"] == "TEST"], lambda r: _max_abs(_z(r, mean, scale)))


def machine_baseline(df: pd.DataFrame) -> pd.DataFrame:
    parts = []
    for machine, mdf in df.groupby("machine_id"):
        mean, scale = _stats(mdf[mdf["role"] == "COMMISSIONING"])
        parts.append(_run_level(mdf[mdf["role"] == "TEST"],
                                lambda r, mean=mean, scale=scale: _max_modality_rms(_z(r, mean, scale))))
    return pd.concat(parts, ignore_index=True)


def one_class_ml(df: pd.DataFrame, seed: int = 0) -> pd.DataFrame:
    parts = []
    for machine, mdf in df.groupby("machine_id"):
        train = mdf[mdf["role"] == "COMMISSIONING"][FEATURE_NAMES].astype(float)
        # The ML model cannot take empty cells; it is the only method that fills them,
        # with the commissioning median (stated in the report).
        fill = train.median()
        mu, sd = train.mean(), train.std().replace(0, 1.0)
        model = IsolationForest(n_estimators=200, random_state=seed).fit(((train.fillna(fill) - mu) / sd).to_numpy())
        ref = float(np.percentile(-model.score_samples(((train.fillna(fill) - mu) / sd).to_numpy()), 99))

        def score(rdf, model=model, fill=fill, mu=mu, sd=sd, ref=ref):
            x = ((rdf[FEATURE_NAMES].astype(float).fillna(fill) - mu) / sd).to_numpy()
            return -model.score_samples(x) / ref * config.T_WARN

        parts.append(_run_level(mdf[mdf["role"] == "TEST"], score))
    return pd.concat(parts, ignore_index=True)
