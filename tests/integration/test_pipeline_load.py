import os
import uuid
from datetime import datetime, timezone

import pytest
from cassandra.cluster import Cluster

from pipeline.load import load_to_cassandra


pytestmark = pytest.mark.integration


def _session():
    host = os.getenv("CASSANDRA_HOST", "127.0.0.1")
    port = int(os.getenv("CASSANDRA_PORT", "9042"))
    cluster = Cluster([host], port=port)
    return cluster, cluster.connect("smart_city")


def test_load_to_cassandra_inserts_cleaned_and_stats() -> None:
    base = {
        "sensor_id": "CV-001",
        "timestamp": "2026-12-21 12:00:00",
        "city": "Tunis",
        "neighborhood": "Centre Ville",
        "temperature": 25.4,
        "humidity": 60.2,
        "air_quality": 42,
        "pressure": 1012.5,
    }
    dup = dict(base)
    bad = dict(base)
    bad["timestamp"] = "2026-12-21 12:05:00"
    bad["temperature"] = 999.0  # anomaly -> dropped
    missing = dict(base)
    missing["timestamp"] = "2026-12-21 12:10:00"
    missing.pop("pressure")  # missing -> dropped

    report = load_to_cassandra(
        host=os.getenv("CASSANDRA_HOST", "127.0.0.1"),
        port=int(os.getenv("CASSANDRA_PORT", "9042")),
        keyspace="smart_city",
        records=[base, dup, bad, missing],
        source="integration-test",
    )

    assert report["raw_count"] == 4
    assert report["cleaned_count"] == 1
    assert report["inserted_count"] == 1
    assert report["duplicate_count"] == 1
    assert report["anomaly_count"] == 1
    assert report["missing_count"] == 1

    cluster, session = _session()
    try:
        row = session.execute(
            """
            SELECT sensor_id, temperature, humidity, air_quality, pressure
            FROM readings_by_neighborhood
            WHERE city=%s AND neighborhood=%s AND day=%s AND ts=%s AND sensor_id=%s
            """,
            ("Tunis", "Centre Ville", datetime(2026, 12, 21, tzinfo=timezone.utc).date(),
             datetime(2026, 12, 21, 12, 0, 0, tzinfo=timezone.utc), "CV-001"),
        ).one()
        assert row is not None
        assert row.temperature == 25.4

        latest = session.execute(
            "SELECT last_ts, temperature FROM sensor_latest WHERE city=%s AND sensor_id=%s",
            ("Tunis", "CV-001"),
        ).one()
        assert latest is not None
        assert latest.temperature == 25.4

        run_id = uuid.UUID(report["run_id"])
        run = session.execute(
            "SELECT raw_count, cleaned_count, duplicate_count, missing_count, anomaly_count, source FROM cleaning_runs WHERE run_id=%s",
            (run_id,),
        ).one()
        assert run is not None
        assert run.raw_count == 4
        assert run.cleaned_count == 1
        assert run.duplicate_count == 1
        assert run.missing_count == 1
        assert run.anomaly_count == 1
        assert run.source == "integration-test"
    finally:
        cluster.shutdown()
