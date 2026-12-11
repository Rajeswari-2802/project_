from sqlalchemy import Column, Integer, String, Float, DateTime
from sqlalchemy.sql import func

from database.connection import Base


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(String(50), index=True, nullable=False)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)

    operating_state = Column(String(30), nullable=False)
    anomaly_score = Column(Float, nullable=True)
    condition = Column(String(30), nullable=False)
    severity = Column(String(30), nullable=False)
    health_score = Column(Float, nullable=True)

    # Per-fault probabilities (nullable — only filled when classifier runs)
    prob_healthy = Column(Float, nullable=True)
    prob_bearing = Column(Float, nullable=True)
    prob_misalignment = Column(Float, nullable=True)
    prob_imbalance = Column(Float, nullable=True)
    prob_loosening = Column(Float, nullable=True)
    prob_electrical = Column(Float, nullable=True)