from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.sql import func

from database.connection import Base


# Roles, from highest to lowest access.
SUPER_ADMIN = "SUPER_ADMIN"        # whole platform, all companies
COMPANY_ADMIN = "COMPANY_ADMIN"    # manages one company's machines, sensors and users
TECHNICIAN = "TECHNICIAN"          # views data, acknowledges/resolves alerts
OPERATOR = "OPERATOR"              # views data, acknowledges alerts

ROLES = [SUPER_ADMIN, COMPANY_ADMIN, TECHNICIAN, OPERATOR]


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    # NULL only for SUPER_ADMIN; every other role belongs to exactly one company.
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=True, index=True)
    name = Column(String(150), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(30), nullable=False)
    active = Column(Boolean, default=True, nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
