"""ORM table and request/response schemas for sensor records."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict
from sqlalchemy import JSON, Column, DateTime, Float, Integer, String
from sqlalchemy.dialects.postgresql import JSONB

from database import Base

# JSONB on PostgreSQL (production), plain JSON elsewhere (tests, local runs).
JsonType = JSON().with_variant(JSONB(), "postgresql")


class SensorRecord(Base):
    __tablename__ = "sensor_data"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String, index=True)
    timestamp = Column(DateTime, index=True)

    temperature = Column(Float)
    humidity = Column(Float)
    pressure = Column(Float)
    voltage = Column(Float)
    current = Column(Float)

    acceleration = Column(JsonType)  # {x, y, z}
    gyroscope = Column(JsonType)  # {x, y, z}
    gps = Column(JsonType)  # {lat, lon}


class Vec3(BaseModel):
    x: float
    y: float
    z: float


class GPS(BaseModel):
    lat: float
    lon: float


class SensorPayload(BaseModel):
    device_id: str
    timestamp: datetime
    temperature: float
    humidity: float
    pressure: float
    acceleration: Vec3
    gyroscope: Vec3
    voltage: float
    current: float
    gps: GPS


class SensorResponse(SensorPayload):
    model_config = ConfigDict(from_attributes=True)

    id: int
