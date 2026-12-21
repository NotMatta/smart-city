from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from cassandra.cluster import Session

from generator.config import CITY, NEIGHBORHOODS


def _dt(value: Any) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if isinstance(value, str):
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
            try:
                dt = datetime.strptime(value, fmt)
                return dt.replace(tzinfo=timezone.utc)
            except ValueError:
                continue
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc) if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    return None


def _iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def get_overview(session: Session, active_within_minutes: int = 60) -> dict[str, Any]:
    sensors = list(session.execute("SELECT city, neighborhood, sensor_id FROM sensors WHERE city=%s", (CITY,)))
    latest_rows = list(session.execute("SELECT sensor_id, neighborhood, last_ts, temperature, humidity, air_quality, pressure FROM sensor_latest WHERE city=%s", (CITY,)))

    latest_by_sensor = {r.sensor_id: r for r in latest_rows}
    now_ref = max((r.last_ts for r in latest_rows if r.last_ts), default=None)
    cutoff = (now_ref - timedelta(minutes=active_within_minutes)) if now_ref else None

    active = 0
    inactive = 0
    for s in sensors:
        last = latest_by_sensor.get(s.sensor_id)
        if cutoff and last and last.last_ts and last.last_ts >= cutoff:
            active += 1
        else:
            inactive += 1

    temps = [r.temperature for r in latest_rows if r.temperature is not None]
    hums = [r.humidity for r in latest_rows if r.humidity is not None]
    aqs = [r.air_quality for r in latest_rows if r.air_quality is not None]

    distribution: dict[str, int] = {n: 0 for n in NEIGHBORHOODS}
    for s in sensors:
        if s.neighborhood in distribution:
            distribution[s.neighborhood] += 1

    # total measurements (sum per neighborhood/day partitions can be expensive; use lightweight count across recent known partitions if present)
    # For this project scale we count from readings_by_neighborhood by querying per neighborhood/day is not possible without day.
    # We'll return latest-based totals plus cleaning_runs inserted totals for an honest "collected" figure.
    run_rows = list(session.execute("SELECT inserted_count, raw_count FROM cleaning_runs"))
    total_measurements = sum((r.inserted_count or 0) for r in run_rows)
    total_raw = sum((r.raw_count or 0) for r in run_rows)

    return {
        "city": CITY,
        "total_sensors": len(sensors),
        "active_sensors": active,
        "inactive_sensors": inactive,
        "active_within_minutes": active_within_minutes,
        "reference_time": _iso(now_ref),
        "total_measurements": total_measurements,
        "total_raw_measurements": total_raw,
        "average_temperature": round(sum(temps) / len(temps), 2) if temps else None,
        "average_humidity": round(sum(hums) / len(hums), 2) if hums else None,
        "average_air_quality": round(sum(aqs) / len(aqs), 2) if aqs else None,
        "sensor_distribution": [{"neighborhood": k, "count": v} for k, v in distribution.items()],
    }


def list_sensors(session: Session) -> list[dict[str, Any]]:
    rows = list(session.execute("SELECT city, neighborhood, sensor_id, latitude, longitude, status FROM sensors WHERE city=%s", (CITY,)))
    rows.sort(key=lambda r: (r.neighborhood, r.sensor_id))
    return [
        {
            "city": r.city,
            "neighborhood": r.neighborhood,
            "sensor_id": r.sensor_id,
            "latitude": r.latitude,
            "longitude": r.longitude,
            "status": r.status,
        }
        for r in rows
    ]


def get_readings(
    session: Session,
    *,
    neighborhood: str,
    day: str,
    sensor_id: str | None = None,
    from_ts: datetime | None = None,
    to_ts: datetime | None = None,
    limit: int = 500,
) -> list[dict[str, Any]]:
    day_date = datetime.strptime(day, "%Y-%m-%d").date()
    base = (
        "SELECT city, neighborhood, day, ts, sensor_id, temperature, humidity, air_quality, pressure "
        "FROM readings_by_neighborhood WHERE city=%s AND neighborhood=%s AND day=%s"
    )
    params: list[Any] = [CITY, neighborhood, day_date]
    # sensor_id is after ts in clustering key; filter in Python for demo simplicity/compatibility.
    rows = list(session.execute(base + " LIMIT %s", (*params, max(limit * 5, limit))))
    out = []
    for r in rows:
        ts = r.ts
        if sensor_id and r.sensor_id != sensor_id:
            continue
        if from_ts and ts < from_ts:
            continue
        if to_ts and ts > to_ts:
            continue
        out.append(
            {
                "city": r.city,
                "neighborhood": r.neighborhood,
                "day": str(r.day),
                "timestamp": _iso(ts),
                "sensor_id": r.sensor_id,
                "temperature": r.temperature,
                "humidity": r.humidity,
                "air_quality": r.air_quality,
                "pressure": r.pressure,
            }
        )
    out.sort(key=lambda x: x["timestamp"] or "")
    return out[:limit]


def get_neighborhood_analytics(session: Session, day: str) -> list[dict[str, Any]]:
    day_date = datetime.strptime(day, "%Y-%m-%d").date()
    result = []
    for neighborhood in NEIGHBORHOODS:
        rows = list(
            session.execute(
                """
                SELECT temperature, humidity, air_quality, pressure
                FROM readings_by_neighborhood
                WHERE city=%s AND neighborhood=%s AND day=%s
                """,
                (CITY, neighborhood, day_date),
            )
        )
        def avg(vals):
            vals = [v for v in vals if v is not None]
            return round(sum(vals) / len(vals), 2) if vals else None
        result.append(
            {
                "neighborhood": neighborhood,
                "readings": len(rows),
                "avg_temperature": avg([r.temperature for r in rows]),
                "avg_humidity": avg([r.humidity for r in rows]),
                "avg_air_quality": avg([r.air_quality for r in rows]),
                "avg_pressure": avg([r.pressure for r in rows]),
            }
        )
    return result


def get_quality_latest(session: Session, limit: int = 20) -> list[dict[str, Any]]:
    # cleaning_runs is partitioned by run_id; for demo we select and sort in app (small table).
    rows = list(session.execute("SELECT run_id, started_at, finished_at, source, raw_count, cleaned_count, inserted_count, duplicate_count, missing_count, invalid_count, anomaly_count, notes FROM cleaning_runs"))
    rows.sort(key=lambda r: r.started_at or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
    out = []
    for r in rows[:limit]:
        out.append(
            {
                "run_id": str(r.run_id),
                "started_at": _iso(r.started_at),
                "finished_at": _iso(r.finished_at),
                "source": r.source,
                "raw_count": r.raw_count,
                "cleaned_count": r.cleaned_count,
                "inserted_count": r.inserted_count,
                "duplicate_count": r.duplicate_count,
                "missing_count": r.missing_count,
                "invalid_count": r.invalid_count,
                "anomaly_count": r.anomaly_count,
                "notes": r.notes,
            }
        )
    return out


def get_cluster_status(session: Session) -> dict[str, Any]:
    # local node
    local_rows = list(session.execute("SELECT rpc_address, data_center, rack, release_version, cluster_name FROM system.local"))
    peer_rows = list(session.execute("SELECT peer, data_center, rack, release_version FROM system.peers"))
    nodes = []
    cluster_name = "SmartCityCluster"
    for r in local_rows:
        cluster_name = getattr(r, "cluster_name", cluster_name) or cluster_name
        nodes.append({
            "address": str(r.rpc_address),
            "data_center": r.data_center,
            "rack": r.rack,
            "release_version": r.release_version,
            "status": "UP",
            "type": "local",
        })
    for r in peer_rows:
        nodes.append({
            "address": str(r.peer),
            "data_center": r.data_center,
            "rack": r.rack,
            "release_version": r.release_version,
            "status": "UP",  # visible in peers; full liveness is shown via nodetool in demo
            "type": "peer",
        })

    # replication factor from schema
    ks_rows = list(session.execute("SELECT replication FROM system_schema.keyspaces WHERE keyspace_name=%s", ("smart_city",)))
    ks = ks_rows[0] if ks_rows else None
    replication = dict(ks.replication) if ks and getattr(ks, "replication", None) else {}

    # record count estimate: sum cleaning_runs inserted counts (honest/demo-friendly)
    run_rows = list(session.execute("SELECT inserted_count FROM cleaning_runs"))
    record_count = sum((r.inserted_count or 0) for r in run_rows)

    return {
        "cluster_name": cluster_name,
        "node_count": len(nodes),
        "nodes": nodes,
        "replication": replication,
        "record_count": record_count,
        "note": "Use nodetool status/storage and scripts/cluster_demo.sh for full liveness/perf/failure demo.",
    }
