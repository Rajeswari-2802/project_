"""
Operating-state identification (Paper 2, Section III-B).

A loom behaves differently when idle, weaving normally or under high load.
Comparing a high-load window against an idle baseline would raise false
alarms, so every window is first labelled with a state, and each state has
its own baseline.

The state comes from motor current RMS, which follows motor load directly.
"""

from typing import List, Optional

from services.health import config


def classify_state(current_rms: Optional[float]) -> str:
    if current_rms is None:
        return "UNKNOWN"          # current sensor missing: cannot choose a baseline
    if current_rms < config.OFF_MAX_CURRENT_A:
        return "OFF"
    if current_rms < config.IDLE_MAX_CURRENT_A:
        return "IDLE"
    if current_rms >= config.HIGH_LOAD_MIN_CURRENT_A:
        return "HIGH_LOAD"
    return "RUN"


def is_stable(state: str, previous_states: List[str]) -> bool:
    """
    True if the last STABLE_WINDOWS windows (this one included) share one state.
    During start-up and load changes the state is not stable, and the baseline
    is not updated (Paper 2: adaptation is paused during transitions).
    """
    needed = config.STABLE_WINDOWS - 1
    recent = previous_states[:needed]
    return len(recent) == needed and all(s == state for s in recent)
