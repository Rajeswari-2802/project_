"""Generate synthetic training data for SUMA-TEX V2 (physics-based)."""

import numpy as np
import pandas as pd
from pathlib import Path


RNG = np.random.default_rng(seed=42)

FEATURE_NAMES = [
    "vibration_rms", "vibration_peak", "crest_factor",
    "dominant_frequency", "vibration_spectral_energy",
    "amp_1x_rpm", "amp_2x_rpm", "amp_05x_rpm", "amp_bpfo",
    "acoustic_rms", "zcr", "mfcc_1", "mfcc_2", "acoustic_spectral_energy",
    "temperature", "temperature_trend", "temperature_rate",
    "current_rms", "current_peak", "current_variation", "current_thd",
    "rpm_normalized", "load_normalized", "runtime_hours",
]


def _healthy(n):
    return pd.DataFrame({
        "vibration_rms": RNG.normal(1.8, 0.15, n),
        "vibration_peak": RNG.normal(4.5, 0.4, n),
        "crest_factor": RNG.normal(2.5, 0.15, n),
        "dominant_frequency": RNG.normal(48.0, 1.5, n),
        "vibration_spectral_energy": RNG.normal(0.9, 0.08, n),
        "amp_1x_rpm": RNG.normal(0.30, 0.04, n),
        "amp_2x_rpm": RNG.normal(0.12, 0.02, n),
        "amp_05x_rpm": RNG.normal(0.05, 0.01, n),
        "amp_bpfo": RNG.normal(0.08, 0.02, n),
        "acoustic_rms": RNG.normal(0.32, 0.03, n),
        "zcr": RNG.normal(0.18, 0.02, n),
        "mfcc_1": RNG.normal(-12.4, 0.8, n),
        "mfcc_2": RNG.normal(8.1, 0.6, n),
        "acoustic_spectral_energy": RNG.normal(0.41, 0.04, n),
        "temperature": RNG.normal(48.0, 0.8, n),
        "temperature_trend": RNG.normal(0.0, 0.02, n),
        "temperature_rate": RNG.normal(0.0, 0.01, n),
        "current_rms": RNG.normal(4.3, 0.15, n),
        "current_peak": RNG.normal(6.1, 0.3, n),
        "current_variation": RNG.normal(0.15, 0.02, n),
        "current_thd": RNG.normal(3.2, 0.3, n),
        "rpm_normalized": RNG.normal(1.0, 0.02, n),
        "load_normalized": RNG.normal(0.65, 0.05, n),
        "runtime_hours": RNG.uniform(0, 5000, n),
        "label": ["HEALTHY"] * n,
    })


def _bearing(n):
    return pd.DataFrame({
        "vibration_rms": RNG.normal(3.8, 0.4, n),
        "vibration_peak": RNG.normal(10.5, 1.2, n),
        "crest_factor": RNG.normal(4.6, 0.3, n),
        "dominant_frequency": RNG.normal(51.5, 2.0, n),
        "vibration_spectral_energy": RNG.normal(1.8, 0.2, n),
        "amp_1x_rpm": RNG.normal(0.55, 0.08, n),
        "amp_2x_rpm": RNG.normal(0.20, 0.04, n),
        "amp_05x_rpm": RNG.normal(0.06, 0.01, n),
        "amp_bpfo": RNG.normal(1.20, 0.15, n),
        "acoustic_rms": RNG.normal(0.68, 0.06, n),
        "zcr": RNG.normal(0.32, 0.03, n),
        "mfcc_1": RNG.normal(-18.0, 1.2, n),
        "mfcc_2": RNG.normal(11.0, 0.8, n),
        "acoustic_spectral_energy": RNG.normal(0.85, 0.08, n),
        "temperature": RNG.normal(52.0, 1.2, n),
        "temperature_trend": RNG.normal(0.05, 0.02, n),
        "temperature_rate": RNG.normal(0.02, 0.01, n),
        "current_rms": RNG.normal(4.6, 0.20, n),
        "current_peak": RNG.normal(6.6, 0.35, n),
        "current_variation": RNG.normal(0.22, 0.03, n),
        "current_thd": RNG.normal(3.6, 0.3, n),
        "rpm_normalized": RNG.normal(1.0, 0.02, n),
        "load_normalized": RNG.normal(0.65, 0.05, n),
        "runtime_hours": RNG.uniform(3000, 8000, n),
        "label": ["BEARING"] * n,
    })


def _misalignment(n):
    return pd.DataFrame({
        "vibration_rms": RNG.normal(3.2, 0.3, n),
        "vibration_peak": RNG.normal(7.8, 0.7, n),
        "crest_factor": RNG.normal(3.1, 0.25, n),
        "dominant_frequency": RNG.normal(96.0, 3.0, n),
        "vibration_spectral_energy": RNG.normal(1.5, 0.15, n),
        "amp_1x_rpm": RNG.normal(0.45, 0.06, n),
        "amp_2x_rpm": RNG.normal(1.40, 0.18, n),
        "amp_05x_rpm": RNG.normal(0.07, 0.02, n),
        "amp_bpfo": RNG.normal(0.15, 0.03, n),
        "acoustic_rms": RNG.normal(0.52, 0.05, n),
        "zcr": RNG.normal(0.24, 0.03, n),
        "mfcc_1": RNG.normal(-15.2, 1.0, n),
        "mfcc_2": RNG.normal(9.5, 0.7, n),
        "acoustic_spectral_energy": RNG.normal(0.68, 0.06, n),
        "temperature": RNG.normal(55.0, 1.3, n),
        "temperature_trend": RNG.normal(0.08, 0.02, n),
        "temperature_rate": RNG.normal(0.03, 0.01, n),
        "current_rms": RNG.normal(4.8, 0.20, n),
        "current_peak": RNG.normal(6.9, 0.35, n),
        "current_variation": RNG.normal(0.20, 0.03, n),
        "current_thd": RNG.normal(3.9, 0.3, n),
        "rpm_normalized": RNG.normal(1.0, 0.02, n),
        "load_normalized": RNG.normal(0.70, 0.05, n),
        "runtime_hours": RNG.uniform(2000, 6000, n),
        "label": ["MISALIGNMENT"] * n,
    })


def _imbalance(n):
    return pd.DataFrame({
        "vibration_rms": RNG.normal(3.5, 0.3, n),
        "vibration_peak": RNG.normal(7.0, 0.6, n),
        "crest_factor": RNG.normal(2.0, 0.15, n),
        "dominant_frequency": RNG.normal(48.0, 2.0, n),
        "vibration_spectral_energy": RNG.normal(1.6, 0.15, n),
        "amp_1x_rpm": RNG.normal(1.80, 0.20, n),
        "amp_2x_rpm": RNG.normal(0.25, 0.05, n),
        "amp_05x_rpm": RNG.normal(0.06, 0.02, n),
        "amp_bpfo": RNG.normal(0.12, 0.02, n),
        "acoustic_rms": RNG.normal(0.48, 0.05, n),
        "zcr": RNG.normal(0.22, 0.02, n),
        "mfcc_1": RNG.normal(-14.0, 1.0, n),
        "mfcc_2": RNG.normal(9.0, 0.7, n),
        "acoustic_spectral_energy": RNG.normal(0.62, 0.06, n),
        "temperature": RNG.normal(50.5, 1.0, n),
        "temperature_trend": RNG.normal(0.03, 0.02, n),
        "temperature_rate": RNG.normal(0.01, 0.01, n),
        "current_rms": RNG.normal(4.5, 0.18, n),
        "current_peak": RNG.normal(6.4, 0.30, n),
        "current_variation": RNG.normal(0.18, 0.02, n),
        "current_thd": RNG.normal(3.4, 0.3, n),
        "rpm_normalized": RNG.normal(1.0, 0.02, n),
        "load_normalized": RNG.normal(0.68, 0.05, n),
        "runtime_hours": RNG.uniform(1000, 5000, n),
        "label": ["IMBALANCE"] * n,
    })


def _loosening(n):
    return pd.DataFrame({
        "vibration_rms": RNG.normal(3.0, 0.3, n),
        "vibration_peak": RNG.normal(8.5, 0.8, n),
        "crest_factor": RNG.normal(3.4, 0.25, n),
        "dominant_frequency": RNG.normal(24.0, 2.5, n),
        "vibration_spectral_energy": RNG.normal(1.3, 0.15, n),
        "amp_1x_rpm": RNG.normal(0.60, 0.08, n),
        "amp_2x_rpm": RNG.normal(0.30, 0.05, n),
        "amp_05x_rpm": RNG.normal(1.10, 0.15, n),
        "amp_bpfo": RNG.normal(0.20, 0.04, n),
        "acoustic_rms": RNG.normal(0.58, 0.05, n),
        "zcr": RNG.normal(0.28, 0.03, n),
        "mfcc_1": RNG.normal(-16.0, 1.1, n),
        "mfcc_2": RNG.normal(10.0, 0.8, n),
        "acoustic_spectral_energy": RNG.normal(0.72, 0.07, n),
        "temperature": RNG.normal(50.0, 1.0, n),
        "temperature_trend": RNG.normal(0.04, 0.02, n),
        "temperature_rate": RNG.normal(0.01, 0.01, n),
        "current_rms": RNG.normal(5.0, 0.25, n),
        "current_peak": RNG.normal(7.5, 0.40, n),
        "current_variation": RNG.normal(0.35, 0.05, n),
        "current_thd": RNG.normal(4.2, 0.4, n),
        "rpm_normalized": RNG.normal(1.0, 0.02, n),
        "load_normalized": RNG.normal(0.65, 0.05, n),
        "runtime_hours": RNG.uniform(4000, 9000, n),
        "label": ["LOOSENING"] * n,
    })


def _electrical(n):
    return pd.DataFrame({
        "vibration_rms": RNG.normal(2.1, 0.25, n),
        "vibration_peak": RNG.normal(5.2, 0.5, n),
        "crest_factor": RNG.normal(2.6, 0.20, n),
        "dominant_frequency": RNG.normal(48.0, 2.0, n),
        "vibration_spectral_energy": RNG.normal(1.0, 0.10, n),
        "amp_1x_rpm": RNG.normal(0.35, 0.05, n),
        "amp_2x_rpm": RNG.normal(0.15, 0.03, n),
        "amp_05x_rpm": RNG.normal(0.06, 0.02, n),
        "amp_bpfo": RNG.normal(0.10, 0.02, n),
        "acoustic_rms": RNG.normal(0.40, 0.04, n),
        "zcr": RNG.normal(0.20, 0.02, n),
        "mfcc_1": RNG.normal(-13.5, 0.9, n),
        "mfcc_2": RNG.normal(8.8, 0.7, n),
        "acoustic_spectral_energy": RNG.normal(0.50, 0.05, n),
        "temperature": RNG.normal(53.0, 1.2, n),
        "temperature_trend": RNG.normal(0.06, 0.02, n),
        "temperature_rate": RNG.normal(0.02, 0.01, n),
        "current_rms": RNG.normal(6.2, 0.40, n),
        "current_peak": RNG.normal(11.5, 1.0, n),
        "current_variation": RNG.normal(0.48, 0.06, n),
        "current_thd": RNG.normal(8.5, 0.8, n),
        "rpm_normalized": RNG.normal(1.0, 0.02, n),
        "load_normalized": RNG.normal(0.70, 0.05, n),
        "runtime_hours": RNG.uniform(500, 4000, n),
        "label": ["ELECTRICAL"] * n,
    })


def generate(n_per_class=800, output_path="ml/data/dataset.csv"):
    print("Generating synthetic training data...")
    frames = [_healthy(n_per_class), _bearing(n_per_class), _misalignment(n_per_class),
              _imbalance(n_per_class), _loosening(n_per_class), _electrical(n_per_class)]
    df = pd.concat(frames, ignore_index=True).sample(frac=1.0, random_state=42).reset_index(drop=True)
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)
    print(f"Saved {len(df)} samples to {output_path}")
    print(df["label"].value_counts())
    return df


if __name__ == "__main__":
    generate()