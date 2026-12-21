from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from generator.config import CITY, METRIC_RANGES, NEIGHBORHOODS, SENSORS_BY_NEIGHBORHOOD


REQUIRED_FIELDS = {
    "sensor_id",
    "timestamp",
    "city",
    "neighborhood",
    "temperature",
    "humidity",
    "air_quality",
    "pressure",
}


@dataclass
class CleaningStats:
    raw_count: int = 0
    cleaned_count: int = 0
    duplicate_count: int = 0
    missing_count: int = 0
    invalid_count: int = 0
    anomaly_count: int = 0
    dropped_count: int = 0
    notes: list[str] = field(default_factory=list)


def _parse_timestamp(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            dt = datetime.strptime(value, fmt)
            return dt.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _coerce_float(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return None
    return None


def _coerce_int(value: Any) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, str):
        try:
            if "." in value:
                f = float(value)
                return int(f) if f.is_integer() else None
            return int(value)
        except ValueError:
            return None
    return None


def clean_record(record: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
    """Validate/normalize a single record.

    Returns (cleaned_record_or_none, issues).
    Rules (explicit):
    - required fields must exist
    - city/neighborhood/sensor_id must be known
    - timestamp must parse; normalized to UTC "YYYY-MM-DD HH:MM:SS"
    - numeric fields must be coercible and within configured ranges
    - invalid/missing/out-of-range records are dropped (counted by caller)
    """
    issues: list[str] = []

    missing = REQUIRED_FIELDS - set(record.keys())
    if missing:
        return None, [f"missing:{','.join(sorted(missing))}"]

    city = record.get("city")
    neighborhood = record.get("neighborhood")
    sensor_id = record.get("sensor_id")
    if city != CITY:
        return None, ["invalid:city"]
    if neighborhood not in NEIGHBORHOODS:
        return None, ["invalid:neighborhood"]
    if sensor_id not in SENSORS_BY_NEIGHBORHOOD.get(neighborhood, []):
        return None, ["invalid:sensor_id"]

    ts = _parse_timestamp(record.get("timestamp"))
    if ts is None:
        return None, ["invalid:timestamp"]

    temperature = _coerce_float(record.get("temperature"))
    humidity = _coerce_float(record.get("humidity"))
    air_quality = _coerce_int(record.get("air_quality"))
    pressure = _coerce_float(record.get("pressure"))

    if temperature is None or humidity is None or air_quality is None or pressure is None:
        # distinguish missing-vs-invalid by original presence/type
        if any(record.get(k) is None for k in ("temperature", "humidity", "air_quality", "pressure")):
            return None, ["missing:value"]
        return None, ["invalid:type"]

    tmin, tmax = METRIC_RANGES["temperature"]
    hmin, hmax = METRIC_RANGES["humidity"]
    amin, amax = METRIC_RANGES["air_quality"]
    pmin, pmax = METRIC_RANGES["pressure"]

    if not (tmin <= temperature <= tmax):
        issues.append("anomaly:temperature")
    if not (hmin <= humidity <= hmax):
        issues.append("anomaly:humidity")
    if not (amin <= air_quality <= amax):
        issues.append("anomaly:air_quality")
    if not (pmin <= pressure <= pmax):
        issues.append("anomaly:pressure")

    # For this project: anomalous/out-of-range records are dropped but counted as anomalies.
    if issues:
        return None, issues

    cleaned = {
        "sensor_id": sensor_id,
        "timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
        "ts": ts,
        "day": ts.date(),
        "city": city,
        "neighborhood": neighborhood,
        "temperature": round(temperature, 2),
        "humidity": round(humidity, 2),
        "air_quality": air_quality,
        "pressure": round(pressure, 2),
        "quality_flags": ["ok"],
    }
    return cleaned, []


def clean_records(records: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], CleaningStats]:
    """Clean records and dedupe on (sensor_id, timestamp).

    Returns (cleaned_records, raw_records_normalized_for_storage, stats).
    """
    stats = CleaningStats(raw_count=len(records))
    seen: set[tuple[str, str]] = set()
    cleaned: list[dict[str, Any]] = []
    raw_rows: list[dict[str, Any]] = []

    for record in records:
        # Keep a raw copy for traceability (best-effort normalized ts/day when possible)
        raw_rows.append(record)

        key = (str(record.get("sensor_id", "")), str(record.get("timestamp", "")))
        if key in seen:
            stats.duplicate_count += 1
            stats.dropped_count += 1
            continue
        seen.add(key)

        cleaned_row, issues = clean_record(record)
        if cleaned_row is None:
            stats.dropped_count += 1
            if any(i.startswith("missing:") for i in issues):
                stats.missing_count += 1
            if any(i.startswith("invalid:") for i in issues):
                stats.invalid_count += 1
            if any(i.startswith("anomaly:") for i in issues):
                stats.anomaly_count += 1
            continue

        cleaned.append(cleaned_row)
        stats.cleaned_count += 1

    return cleaned, raw_rows, stats
