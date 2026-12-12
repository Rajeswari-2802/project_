from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database.connection import SessionLocal
from database.tables import create_all_tables
from api import (
    alerts, auth, companies, data, devices, health, machines, predictions, recordings, sensors,
    telemetry, users,
)
from models.machine import Machine
from models.sensor import Sensor
from models.sensor_data import SensorData
from models.prediction import Prediction
from models.alert import Alert


# ============================================================
# CREATE TABLES ON STARTUP
# ============================================================

create_all_tables()


# ============================================================
# APPLICATION
# ============================================================

app = FastAPI(
    title="SUMA-TEX V2 API",
    description=(
        "Machine-condition intelligence system for textile "
        "machines. Adaptive-baseline anomaly detection with "
        "multi-sensor fusion."
    ),
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# ROUTERS
# ============================================================

app.include_router(auth.router)
app.include_router(companies.router)
app.include_router(users.router)
app.include_router(machines.router)
app.include_router(sensors.router)
app.include_router(devices.router)
app.include_router(telemetry.router)
app.include_router(health.router)
app.include_router(recordings.router)
app.include_router(data.router)
app.include_router(predictions.router)
app.include_router(alerts.router)


# ============================================================
# ROOT
# ============================================================

@app.get("/", tags=["Root"])
def root():
    return {
        "status": "ok",
        "app": "SUMA-TEX V2 API",
        "version": "2.0.0",
        "docs": "/docs",
    }


# ============================================================
# HEALTH CHECK — reads real counts from the database
# ============================================================

@app.get("/health", tags=["Root"])
def health():
    db = SessionLocal()
    try:
        return {
            "status": "healthy",
            "database": {
                "machines":     db.query(Machine).count(),
                "sensors":      db.query(Sensor).count(),
                "sensor_data":  db.query(SensorData).count(),
                "predictions":  db.query(Prediction).count(),
                "alerts":       db.query(Alert).count(),
            },
        }
    finally:
        db.close()