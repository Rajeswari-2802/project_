from database.connection import Base, engine

from models.machine import Machine
from models.sensor import Sensor
from models.sensor_data import SensorData
from models.feature import Feature
from models.prediction import Prediction
from models.alert import Alert


def create_all_tables():
    """Create every table defined in the models."""
    Base.metadata.create_all(bind=engine)


__all__ = [
    "Base",
    "Machine",
    "Sensor",
    "SensorData",
    "Feature",
    "Prediction",
    "Alert",
    "create_all_tables",
]