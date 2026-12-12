from database.connection import Base, engine

from models.company import Company
from models.user import User
from models.machine import Machine
from models.sensor import Sensor
from models.sensor_data import SensorData
from models.feature import Feature
from models.prediction import Prediction
from models.alert import Alert
from models.device import Device
from models.feature_record import FeatureRecord
from models.baseline import BaselineVersion, MachineBaseline
from models.assessment import ConditionAssessment
from models.recording import Recording


def create_all_tables():
    """Create every table defined in the models, then apply small column upgrades."""
    Base.metadata.create_all(bind=engine)

    # create_all() never adds columns to tables that already exist,
    # so older databases are upgraded here.
    from database.migrate import upgrade_existing_tables
    upgrade_existing_tables(engine)


__all__ = [
    "Base",
    "Company",
    "User",
    "Machine",
    "Sensor",
    "SensorData",
    "Feature",
    "Prediction",
    "Alert",
    "Device",
    "FeatureRecord",
    "MachineBaseline",
    "BaselineVersion",
    "ConditionAssessment",
    "Recording",
    "create_all_tables",
]