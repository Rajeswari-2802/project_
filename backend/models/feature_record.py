from sqlalchemy import (
    JSON, Column, DateTime, Integer, String, UniqueConstraint, Index,
)

from database.connection import Base


class FeatureRecord(Base):
    """
    One 17-feature vector for one observation window, as sent by the ESP32-S3
    (payload v1). This is the input to the intelligence layer (Paper 2).

    Raw measurements, extracted features and predictions are kept in separate
    tables. A missing or invalid feature is stored as NULL inside `features`
    and listed in `missing_features` / `invalid_features`. It is never
    replaced by zero.
    """

    __tablename__ = "feature_records"
    __table_args__ = (
        # A Wi-Fi retry re-sends the same (device, seq, window_start): stored once only.
        # window_start is included so a device that reboots and restarts seq at 0
        # is not mistaken for a duplicate.
        UniqueConstraint("device_id", "seq", "window_start", name="uq_feature_records_device_seq_window"),
        Index("ix_feature_records_machine_window", "machine_id", "window_end"),
    )

    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(String(50), nullable=False, index=True)
    device_id = Column(String(64), nullable=False, index=True)
    seq = Column(Integer, nullable=False)

    window_start = Column(DateTime, nullable=False)   # UTC
    window_end = Column(DateTime, nullable=False)     # UTC
    received_at = Column(DateTime, nullable=False)    # UTC, set by the backend

    mode = Column(String(10), nullable=False)               # REAL | DEMO
    schema_version = Column(String(10), nullable=False)     # payload format, e.g. "1.0"
    feature_spec_version = Column(String(10), nullable=False)
    firmware_version = Column(String(30), nullable=True)

    features = Column(JSON, nullable=False)           # {name: float | null} for all 17 names
    sensor_quality = Column(JSON, nullable=False)     # {modality: OK | MISSING | ERROR | DISCONNECTED}
    missing_features = Column(JSON, nullable=False)   # names with no usable value
    invalid_features = Column(JSON, nullable=False)   # names outside the physical range
    quality_status = Column(String(20), nullable=False)  # OK | PARTIAL | SENSOR_ERROR
