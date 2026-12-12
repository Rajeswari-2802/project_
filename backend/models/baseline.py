from sqlalchemy import JSON, Column, DateTime, Integer, String, UniqueConstraint
from sqlalchemy.sql import func

from database.connection import Base


class MachineBaseline(Base):
    """
    The machine fingerprint (Paper 2, Section IV-A): what NORMAL looks like
    for one machine in one operating state.

    stats = {feature_name: {"n": count, "mean": μ, "var": σ², "m2": sum of squares (learning only)}}
    """

    __tablename__ = "machine_baselines"
    __table_args__ = (UniqueConstraint("machine_id", "operating_state", name="uq_baseline_machine_state"),)

    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(String(50), nullable=False, index=True)
    operating_state = Column(String(20), nullable=False)
    status = Column(String(20), nullable=False, default="LEARNING")   # LEARNING | READY
    version = Column(Integer, nullable=False, default=0)                # 0 while learning
    samples = Column(Integer, nullable=False, default=0)                # windows learned from
    adaptations = Column(Integer, nullable=False, default=0)            # updates since last version
    stats = Column(JSON, nullable=False, default=dict)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class BaselineVersion(Base):
    """A frozen copy of a baseline, saved each time its version number goes up (traceability)."""

    __tablename__ = "baseline_versions"

    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(String(50), nullable=False, index=True)
    operating_state = Column(String(20), nullable=False)
    version = Column(Integer, nullable=False)
    samples = Column(Integer, nullable=False)
    reason = Column(String(50), nullable=False)       # READY | ADAPTED | RESET
    stats = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
