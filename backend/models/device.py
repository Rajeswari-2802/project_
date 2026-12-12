from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.sql import func

from database.connection import Base


class Device(Base):
    """
    One ESP32-S3 sensor node, permanently attached to one machine.

    The device proves who it is with a secret key sent in the X-Device-Key
    header. Only a SHA-256 hash of the key is stored, so a leaked database
    does not reveal working keys.
    """

    __tablename__ = "devices"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String(64), unique=True, nullable=False, index=True)
    machine_id = Column(String(50), ForeignKey("machines.machine_id"), nullable=False, index=True)
    key_hash = Column(String(64), nullable=False)
    active = Column(Boolean, default=True, nullable=False)

    firmware_version = Column(String(30), nullable=True)
    last_seen_at = Column(DateTime, nullable=True)   # UTC, when the last valid message arrived
    last_seq = Column(Integer, nullable=True)        # highest sequence number received

    created_at = Column(DateTime(timezone=True), server_default=func.now())
