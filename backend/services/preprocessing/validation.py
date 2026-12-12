"""
Data-quality checks for one incoming feature vector (Paper 2, Section III-A).

Rules
-----
1. Every one of the 17 features in the spec is looked up by name.
2. Absent or null           -> NULL, listed in `missing`.
3. Not a finite number      -> NULL, listed in `invalid` (reason "not_finite").
4. Outside physical range   -> NULL, listed in `invalid` (reason "out_of_range").
5. Sensor reported not OK   -> all features of that sensor become NULL, listed in `missing`.
6. A missing value is NEVER replaced by zero or any other made-up number.
   Later stages decide what to do with a partial vector.

Overall quality_status
    OK            all 17 features usable
    PARTIAL       some features unusable, but every sensor still has usable data
    SENSOR_ERROR  at least one sensor has no usable feature at all
"""

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from services.features.feature_spec import FEATURES, FEATURES_BY_MODALITY, MODALITIES

SENSOR_OK = "OK"
SENSOR_STATES = ["OK", "MISSING", "ERROR", "DISCONNECTED"]

QUALITY_OK = "OK"
QUALITY_PARTIAL = "PARTIAL"
QUALITY_SENSOR_ERROR = "SENSOR_ERROR"


@dataclass
class ValidationResult:
    features: Dict[str, Optional[float]]          # all 17 names; None where unusable
    sensor_quality: Dict[str, str]                # all 4 modalities
    missing: List[str] = field(default_factory=list)
    invalid: List[dict] = field(default_factory=list)   # [{name, value, reason}]
    quality_status: str = QUALITY_OK

    @property
    def usable_count(self) -> int:
        return sum(v is not None for v in self.features.values())


def validate_feature_vector(
    raw_features: Dict[str, Optional[float]],
    raw_quality: Optional[Dict[str, str]] = None,
) -> ValidationResult:
    raw_quality = raw_quality or {}
    sensor_quality = {m: (raw_quality.get(m) or SENSOR_OK).upper() for m in MODALITIES}

    clean: Dict[str, Optional[float]] = {}
    missing: List[str] = []
    invalid: List[dict] = []

    for f in FEATURES:
        # Rule 5: the device itself says this sensor is not working.
        if sensor_quality[f.modality] != SENSOR_OK:
            clean[f.name] = None
            missing.append(f.name)
            continue

        value = raw_features.get(f.name)

        if value is None:                                       # Rule 2
            clean[f.name] = None
            missing.append(f.name)
            continue

        try:
            number = float(value)
        except (TypeError, ValueError):
            number = float("nan")

        if not math.isfinite(number):                           # Rule 3
            clean[f.name] = None
            invalid.append({"name": f.name, "value": str(value), "reason": "not_finite"})
            continue

        too_low = f.valid_min is not None and number < f.valid_min
        too_high = f.valid_max is not None and number > f.valid_max
        if too_low or too_high:                                 # Rule 4
            clean[f.name] = None
            invalid.append({"name": f.name, "value": number, "reason": "out_of_range"})
            continue

        clean[f.name] = number

    # Overall status
    if not missing and not invalid:
        status = QUALITY_OK
    elif any(all(clean[n] is None for n in names) for names in FEATURES_BY_MODALITY.values()):
        status = QUALITY_SENSOR_ERROR
    else:
        status = QUALITY_PARTIAL

    return ValidationResult(
        features=clean,
        sensor_quality=sensor_quality,
        missing=missing,
        invalid=invalid,
        quality_status=status,
    )
