from datetime import datetime, timezone

from generator.config import CITY, NEIGHBORHOODS, SENSORS_BY_NEIGHBORHOOD
from generator.simulator import GeneratorConfig, generate_readings


def _collect(**overrides):
    base = dict(
        start=datetime(2026, 12, 21, 10, 0, 0, tzinfo=timezone.utc),
        interval_seconds=300,
        count_per_sensor=1,
        seed=42,
        anomaly_rate=0.0,
    )
    base.update(overrides)
    return list(generate_readings(GeneratorConfig(**base)))


def test_generates_one_reading_per_sensor_per_tick() -> None:
    rows = _collect(count_per_sensor=2)
    expected = len(NEIGHBORHOODS) * 3 * 2  # 5 neighborhoods * 3 sensors * 2 ticks
    assert len(rows) == expected


def test_schema_and_allowed_values() -> None:
    rows = _collect()
    assert rows
    for row in rows:
        assert row["city"] == CITY
        assert row["neighborhood"] in NEIGHBORHOODS
        assert row["sensor_id"] in SENSORS_BY_NEIGHBORHOOD[row["neighborhood"]]
        assert set(["sensor_id", "timestamp", "city", "neighborhood", "temperature", "humidity", "air_quality", "pressure"]).issubset(row.keys())
        assert isinstance(row["temperature"], float)
        assert isinstance(row["humidity"], float)
        assert isinstance(row["air_quality"], int)
        assert isinstance(row["pressure"], float)
        assert row["timestamp"].startswith("2026-")


def test_reproducible_with_seed() -> None:
    a = _collect(seed=123, count_per_sensor=2)
    b = _collect(seed=123, count_per_sensor=2)
    assert a == b


def test_different_seed_changes_values() -> None:
    a = _collect(seed=1)
    b = _collect(seed=2)
    assert a != b


def test_timestamps_advance_by_interval() -> None:
    rows = _collect(count_per_sensor=3, interval_seconds=600)
    # first sensor's timestamps across ticks
    cv = [r["timestamp"] for r in rows if r["sensor_id"] == "CV-001"]
    assert cv == [
        "2026-12-21 10:00:00",
        "2026-12-21 10:10:00",
        "2026-12-21 10:20:00",
    ]


def test_anomaly_rate_zero_has_no_obvious_anomalies() -> None:
    rows = _collect(anomaly_rate=0.0, count_per_sensor=5)
    for r in rows:
        assert -10 <= r["temperature"] <= 55
        assert 0 <= r["humidity"] <= 100
        assert 0 <= r["air_quality"] <= 500
        assert 950 <= r["pressure"] <= 1050
        assert set(r.keys()) == {"sensor_id", "timestamp", "city", "neighborhood", "temperature", "humidity", "air_quality", "pressure"}


def test_anomaly_rate_one_produces_some_invalid_or_duplicate_records() -> None:
    rows = _collect(anomaly_rate=1.0, count_per_sensor=3)
    # some rows should be missing fields, bad type, out-of-range, or duplicates
    invalid = 0
    seen = set()
    duplicates = 0
    for r in rows:
        key = (r.get("sensor_id"), r.get("timestamp"))
        if key in seen:
            duplicates += 1
        seen.add(key)
        if "pressure" not in r:
            invalid += 1
        elif not isinstance(r.get("air_quality"), int):
            invalid += 1
        elif not (-10 <= float(r.get("temperature", 0)) <= 55):
            invalid += 1
        elif not (0 <= float(r.get("humidity", 0)) <= 100):
            invalid += 1
    assert invalid > 0 or duplicates > 0
