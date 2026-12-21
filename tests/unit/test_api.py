from datetime import datetime, timezone

from fastapi.testclient import TestClient

import api.main as main


class FakeRow:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


class FakeSession:
    def execute(self, query, params=None):
        q = str(query)
        if "FROM sensors" in q:
            return [
                FakeRow(city="Tunis", neighborhood="Centre Ville", sensor_id="CV-001", latitude=36.8, longitude=10.18, status="active"),
                FakeRow(city="Tunis", neighborhood="La Marsa", sensor_id="LM-001", latitude=36.87, longitude=10.32, status="active"),
            ]
        if "FROM sensor_latest" in q:
            return [
                FakeRow(sensor_id="CV-001", neighborhood="Centre Ville", last_ts=datetime(2026, 12, 21, 10, 0, tzinfo=timezone.utc), temperature=25.0, humidity=50.0, air_quality=40, pressure=1012.0),
                FakeRow(sensor_id="LM-001", neighborhood="La Marsa", last_ts=datetime(2026, 12, 21, 9, 0, tzinfo=timezone.utc), temperature=24.0, humidity=60.0, air_quality=30, pressure=1013.0),
            ]
        if "FROM cleaning_runs" in q and "inserted_count, raw_count" in q:
            return [FakeRow(inserted_count=10, raw_count=12)]
        if "FROM cleaning_runs" in q:
            return [FakeRow(run_id="11111111-1111-1111-1111-111111111111", started_at=datetime(2026,12,21,10,0,tzinfo=timezone.utc), finished_at=datetime(2026,12,21,10,0,5,tzinfo=timezone.utc), source="test", raw_count=12, cleaned_count=10, inserted_count=10, duplicate_count=1, missing_count=1, invalid_count=0, anomaly_count=0, notes=None)]
        if "FROM readings_by_neighborhood" in q:
            return [
                FakeRow(city="Tunis", neighborhood="Centre Ville", day=datetime(2026,12,21).date(), ts=datetime(2026,12,21,10,0,tzinfo=timezone.utc), sensor_id="CV-001", temperature=25.0, humidity=50.0, air_quality=40, pressure=1012.0),
                FakeRow(city="Tunis", neighborhood="Centre Ville", day=datetime(2026,12,21).date(), ts=datetime(2026,12,21,10,5,tzinfo=timezone.utc), sensor_id="CV-001", temperature=26.0, humidity=51.0, air_quality=41, pressure=1012.2),
            ]
        if "FROM system.local" in q:
            return [FakeRow(rpc_address="127.0.0.1", data_center="dc1", rack="rack1", release_version="4.1.5")]
        if "FROM system.peers" in q:
            return []
        if "FROM system_schema.keyspaces" in q:
            return [FakeRow(replication={"class": "org.apache.cassandra.locator.SimpleStrategy", "replication_factor": "1"})]
        return []


def _client(monkeypatch):
    fake = FakeSession()
    monkeypatch.setattr(main.db, "connect", lambda: fake)
    monkeypatch.setattr(main.db, "close", lambda: None)
    return TestClient(main.app)


def test_health(monkeypatch):
    client = _client(monkeypatch)
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_overview(monkeypatch):
    client = _client(monkeypatch)
    r = client.get("/stats/overview")
    assert r.status_code == 200
    body = r.json()
    assert body["total_sensors"] == 2
    assert body["total_measurements"] == 10
    assert len(body["sensor_distribution"]) == 5


def test_sensors(monkeypatch):
    client = _client(monkeypatch)
    r = client.get("/sensors")
    assert r.status_code == 200
    assert r.json()["items"][0]["sensor_id"] == "CV-001"


def test_readings(monkeypatch):
    client = _client(monkeypatch)
    r = client.get("/readings", params={"neighborhood": "Centre Ville", "day": "2026-12-21", "sensor_id": "CV-001"})
    assert r.status_code == 200
    items = r.json()["items"]
    assert len(items) == 2
    assert items[0]["sensor_id"] == "CV-001"


def test_quality_latest(monkeypatch):
    client = _client(monkeypatch)
    r = client.get("/quality/latest")
    assert r.status_code == 200
    assert r.json()["items"][0]["raw_count"] == 12


def test_cluster_status(monkeypatch):
    client = _client(monkeypatch)
    r = client.get("/cluster/status")
    assert r.status_code == 200
    body = r.json()
    assert body["node_count"] == 1
    assert body["record_count"] == 10
