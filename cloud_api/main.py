"""Cloud API: receives sensor records from the edge (Microservice C), stores
them in PostgreSQL and serves history to the dashboard."""

import os
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from sqlalchemy.orm import Session

from database import Base, engine, get_db
from models import SensorPayload, SensorRecord, SensorResponse

API_KEY = os.getenv("API_KEY", "")
if not API_KEY:
    raise RuntimeError("Set the API_KEY environment variable before starting the API.")

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Cloud API: Edge Computing project",
    description="Receives, stores and serves IoT sensor data forwarded by the edge node.",
    version="1.1.0",
)


def verify_api_key(x_api_key: str = Header(...)) -> str:
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return x_api_key


@app.post("/data", response_model=SensorResponse, status_code=201)
def receive_data(
    payload: SensorPayload,
    db: Session = Depends(get_db),
    _: str = Depends(verify_api_key),
) -> SensorRecord:
    """Store one sensor record sent by Microservice C."""
    record = SensorRecord(
        device_id=payload.device_id,
        timestamp=payload.timestamp,
        temperature=payload.temperature,
        humidity=payload.humidity,
        pressure=payload.pressure,
        voltage=payload.voltage,
        current=payload.current,
        acceleration=payload.acceleration.model_dump(),
        gyroscope=payload.gyroscope.model_dump(),
        gps=payload.gps.model_dump(),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@app.get("/data", response_model=list[SensorResponse])
def get_data(
    limit: int = Query(100, ge=1, le=1000),
    device_id: str | None = None,
    since: datetime | None = None,
    db: Session = Depends(get_db),
    _: str = Depends(verify_api_key),
) -> list[SensorRecord]:
    """Return recent records, newest first, optionally filtered by device and start time."""
    query = db.query(SensorRecord)
    if device_id:
        query = query.filter(SensorRecord.device_id == device_id)
    if since:
        query = query.filter(SensorRecord.timestamp >= since)
    return query.order_by(SensorRecord.timestamp.desc()).limit(limit).all()


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness probe used by K3s and the dashboard."""
    return {"status": "ok", "timestamp": datetime.now(timezone.utc).isoformat()}
