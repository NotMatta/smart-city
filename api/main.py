from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from api.db import CassandraClient
from api.service import (
    get_cluster_status,
    get_neighborhood_analytics,
    get_overview,
    get_quality_latest,
    get_readings,
    list_sensors,
)

db = CassandraClient()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.connect()
    try:
        yield
    finally:
        db.close()


app = FastAPI(title="Smart City IoT API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _parse_dt(value: str | None):
    if value is None:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid datetime: {value}") from e


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/stats/overview")
def overview(active_within_minutes: int = Query(default=60, ge=1, le=24 * 60)):
    return get_overview(db.connect(), active_within_minutes=active_within_minutes)


@app.get("/sensors")
def sensors():
    return {"items": list_sensors(db.connect())}


@app.get("/sensors/locations")
def sensor_locations():
    return {"items": list_sensors(db.connect())}


@app.get("/readings")
def readings(
    neighborhood: str = Query(...),
    day: str = Query(..., description="YYYY-MM-DD"),
    sensor_id: str | None = None,
    from_ts: str | None = Query(default=None, alias="from"),
    to_ts: str | None = Query(default=None, alias="to"),
    limit: int = Query(default=500, ge=1, le=5000),
):
    try:
        return {
            "items": get_readings(
                db.connect(),
                neighborhood=neighborhood,
                day=day,
                sensor_id=sensor_id,
                from_ts=_parse_dt(from_ts),
                to_ts=_parse_dt(to_ts),
                limit=limit,
            )
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@app.get("/analytics/neighborhoods")
def neighborhood_analytics(day: str = Query(..., description="YYYY-MM-DD")):
    try:
        return {"items": get_neighborhood_analytics(db.connect(), day=day)}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@app.get("/quality/latest")
def quality_latest(limit: int = Query(default=20, ge=1, le=200)):
    return {"items": get_quality_latest(db.connect(), limit=limit)}


@app.get("/quality/runs")
def quality_runs(limit: int = Query(default=20, ge=1, le=200)):
    return {"items": get_quality_latest(db.connect(), limit=limit)}


@app.get("/cluster/status")
def cluster_status():
    return get_cluster_status(db.connect())
