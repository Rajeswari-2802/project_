from sqlalchemy import Column, Integer, String, Float, DateTime
from sqlalchemy.sql import func

from database.connection import Base


class Feature(Base):
    __tablename__ = "features"

    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(String(50), index=True, nullable=False)
    sensor_id = Column(String(50), index=True, nullable=True)

    # Vibration features
    vibration_rms = Column(Float, nullable=True)
    vibration_peak = Column(Float, nullable=True)
    crest_factor = Column(Float, nullable=True)
    dominant_frequency = Column(Float, nullable=True)
    vibration_spectral_energy = Column(Float, nullable=True)

    # Acoustic features
    acoustic_rms = Column(Float, nullable=True)
    zcr = Column(Float, nullable=True)
    mfcc_1 = Column(Float, nullable=True)
    mfcc_2 = Column(Float, nullable=True)
    acoustic_spectral_energy = Column(Float, nullable=True)

    # Temperature features
    temperature = Column(Float, nullable=True)
    temperature_trend = Column(Float, nullable=True)
    temperature_rate = Column(Float, nullable=True)

    # Current features
    current_rms = Column(Float, nullable=True)
    current_peak = Column(Float, nullable=True)
    current_variation = Column(Float, nullable=True)

    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)