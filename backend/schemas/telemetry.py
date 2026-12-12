"""
Payload v1: what the ESP32-S3 sends every observation window.
Full description for the firmware: docs/payload_v1.md
"""

from datetime import datetime
from typing import Dict, Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

from services.features.feature_spec import FEATURE_NAMES, MODALITIES
from services.preprocessing.validation import SENSOR_STATES

SCHEMA_VERSION = "1.0"


class TelemetryV1(BaseModel):
    schema_version: Literal["1.0"] = Field(..., description="Payload format version")
    device_id: str = Field(..., min_length=1, max_length=64)
    machine_id: str = Field(..., min_length=1, max_length=50)
    seq: int = Field(..., ge=0, description="Increases by 1 for every message; used to drop duplicates")
    window_start: datetime
    window_end: datetime
    mode: Literal["REAL", "DEMO"] = Field(..., description="REAL = hardware, DEMO = simulator")
    firmware_version: Optional[str] = Field(default=None, max_length=30)

    # Values may be null when a sensor could not produce them.
    features: Dict[str, Optional[float]]
    quality: Dict[str, str] = Field(default_factory=dict)

    @field_validator("features")
    @classmethod
    def only_known_features(cls, v: Dict[str, Optional[float]]):
        unknown = sorted(set(v) - set(FEATURE_NAMES))
        if unknown:
            # A wrong or misspelled name means firmware and backend disagree on
            # the feature spec. Reject loudly rather than silently ignore.
            raise ValueError(f"unknown feature name(s): {', '.join(unknown)}")
        return v

    @field_validator("quality")
    @classmethod
    def known_quality_values(cls, v: Dict[str, str]):
        cleaned = {}
        for modality, state in v.items():
            if modality not in MODALITIES:
                raise ValueError(f"unknown sensor '{modality}'; expected one of {MODALITIES}")
            state = str(state).upper()
            if state not in SENSOR_STATES:
                raise ValueError(f"quality for '{modality}' must be one of {SENSOR_STATES}")
            cleaned[modality] = state
        return cleaned

    @model_validator(mode="after")
    def window_order(self):
        if self.window_end < self.window_start:
            raise ValueError("window_end must not be before window_start")
        return self


class TelemetryAck(BaseModel):
    status: Literal["stored", "duplicate"]
    record_id: Optional[int] = None
    quality_status: Optional[str] = None
    missing_features: list = []
    invalid_features: list = []
    condition_status: Optional[str] = None    # from the intelligence layer (Step 5)
    health_indicator: Optional[float] = None  # PROTOTYPE, 0-100
