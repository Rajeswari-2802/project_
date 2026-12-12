from sqlalchemy import JSON, Column, DateTime, Float, Integer, String, Index

from database.connection import Base


class ConditionAssessment(Base):
    """
    The intelligence layer's result for ONE feature window (Paper 2, Section VIII:
    machine ID, timestamp, model version, baseline version, input features,
    missing-data flags, anomaly score and explanation are all stored).

    Kept separate from raw data (sensor_data) and from features (feature_records).
    """

    __tablename__ = "condition_assessments"
    __table_args__ = (Index("ix_assessments_machine_time", "machine_id", "timestamp"),)

    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(String(50), nullable=False, index=True)
    feature_record_id = Column(Integer, nullable=False, index=True)
    timestamp = Column(DateTime, nullable=False)           # UTC, end of the feature window
    mode = Column(String(10), nullable=False)              # REAL | DEMO (copied from the window)

    operating_state = Column(String(20), nullable=False)   # OFF | IDLE | RUN | HIGH_LOAD | UNKNOWN
    state_stable = Column(Integer, nullable=False)          # 1 = same state for STABLE_WINDOWS
    engine_version = Column(String(30), nullable=False)
    baseline_version = Column(Integer, nullable=True)       # None while the baseline is learning

    status = Column(String(30), nullable=False)
    # NORMAL | WARNING | ABNORMAL | CRITICAL | SENSOR_ERROR | INSUFFICIENT_DATA | MACHINE_OFF
    anomaly_score = Column(Float, nullable=True)            # evidence-level fused score
    feature_score = Column(Float, nullable=True)            # feature-level fused score (all 17)
    health_indicator = Column(Float, nullable=True)         # 0-100, PROTOTYPE
    flagged = Column(Integer, nullable=False, default=0)    # this window >= T_WARN
    persistence = Column(Integer, nullable=False, default=0)  # flagged windows in the last PERSIST_WINDOW

    modality_scores = Column(JSON, nullable=False, default=dict)   # {vibration: 1.2, ...}
    agreeing_modalities = Column(JSON, nullable=False, default=list)
    z_scores = Column(JSON, nullable=False, default=dict)          # {feature: z or null}
    top_features = Column(JSON, nullable=False, default=list)      # [{name, z, value, mean}]
    explanation = Column(JSON, nullable=False, default=dict)       # {observed, possible_causes, suggested_inspection, note}
    missing_features = Column(JSON, nullable=False, default=list)
    baseline_progress = Column(JSON, nullable=True)                # {samples, needed} while learning
