import os
import uuid
from datetime import datetime, timezone

import pytest
from cassandra.cluster import Cluster


pytestmark = pytest.mark.integration


def _session():
    host = os.getenv("CASSANDRA_HOST", "127.0.0.1")
    port = int(os.getenv("CASSANDRA_PORT", "9042"))
    cluster = Cluster([host], port=port)
    return cluster, cluster.connect("smart_city")


def test_seeded_sensors_exist() -> None:
    cluster, session = _session()
    try:
        rows = list(session.execute("SELECT city, neighborhood, sensor_id FROM sensors WHERE city='Tunis'"))
        assert len(rows) == 15
        neighborhoods = {r.neighborhood for r in rows}
        assert neighborhoods == {"Centre Ville", "La Marsa", "Ariana", "Carthage", "El Manar"}
    finally:
        cluster.shutdown()


def test_insert_and_read_sample_reading() -> None:
    cluster, session = _session()
    try:
        ts = datetime(2026, 12, 21, 10, 0, 0, tzinfo=timezone.utc)
        day = ts.date()
        session.execute(
            """
            INSERT INTO readings_by_neighborhood (
                city, neighborhood, day, ts, sensor_id, temperature, humidity, air_quality, pressure, quality_flags, ingested_at
            ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """,
            ("Tunis", "Centre Ville", day, ts, "CV-001", 25.4, 60.2, 42, 1012.5, {"ok"}, ts),
        )
        row = session.execute(
            """
            SELECT sensor_id, temperature, humidity, air_quality, pressure
            FROM readings_by_neighborhood
            WHERE city=%s AND neighborhood=%s AND day=%s AND ts=%s AND sensor_id=%s
            """,
            ("Tunis", "Centre Ville", day, ts, "CV-001"),
        ).one()
        assert row is not None
        assert row.sensor_id == "CV-001"
        assert row.temperature == 25.4
        assert row.humidity == 60.2
        assert row.air_quality == 42
        assert row.pressure == 1012.5
    finally:
        cluster.shutdown()


def test_cleaning_run_row_can_be_written() -> None:
    cluster, session = _session()
    try:
        run_id = uuid.uuid4()
        now = datetime.now(timezone.utc)
        session.execute(
            """
            INSERT INTO cleaning_runs (
                run_id, started_at, finished_at, source, raw_count, cleaned_count, inserted_count,
                duplicate_count, missing_count, invalid_count, anomaly_count, notes
            ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """,
            (run_id, now, now, "test", 10, 8, 8, 1, 1, 0, 0, "integration test"),
        )
        row = session.execute("SELECT raw_count, cleaned_count, notes FROM cleaning_runs WHERE run_id=%s", (run_id,)).one()
        assert row is not None
        assert row.raw_count == 10
        assert row.cleaned_count == 8
    finally:
        cluster.shutdown()
