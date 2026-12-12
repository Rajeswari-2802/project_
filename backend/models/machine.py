from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey
from sqlalchemy.sql import func

from database.connection import Base


class Machine(Base):
    __tablename__ = "machines"

    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(String(50), unique=True, nullable=False, index=True)
    # Owning company. NULL = not yet assigned (visible to SUPER_ADMIN only).
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=True, index=True)
    machine_type = Column(String(100), nullable=False)
    manufacturer = Column(String(100), nullable=True)
    model = Column(String(100), nullable=True)
    rated_rpm = Column(Float, nullable=True)
    motor_rating_kw = Column(Float, nullable=True)
    location = Column(String(150), nullable=True)
    active = Column(Boolean, default=True, nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())