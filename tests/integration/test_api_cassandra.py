import os

import pytest
from fastapi.testclient import TestClient

from api.main import app

pytestmark = pytest.mark.integration


def test_api_endpoints_with_cassandra() -> None:
    # Assumes schema+seed already applied and cassandra is running (docker compose up).
    with TestClient(app) as client:
        r = client.get("/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"

        r = client.get("/sensors")
        assert r.status_code == 200
        items = r.json()["items"]
        assert len(items) == 15

        r = client.get("/stats/overview")
        assert r.status_code == 200
        body = r.json()
        assert body["total_sensors"] == 15
        assert len(body["sensor_distribution"]) == 5

        r = client.get("/quality/latest")
        assert r.status_code == 200
        assert "items" in r.json()

        r = client.get("/cluster/status")
        assert r.status_code == 200
        body = r.json()
        assert body["node_count"] >= 1
        assert "replication" in body
