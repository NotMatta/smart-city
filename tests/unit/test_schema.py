from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def test_init_cql_has_expected_objects() -> None:
    cql = (ROOT / "infra/cassandra/init.cql").read_text()
    expected = [
        "CREATE KEYSPACE IF NOT EXISTS smart_city",
        "CREATE TABLE IF NOT EXISTS sensors",
        "CREATE TABLE IF NOT EXISTS readings_by_neighborhood",
        "CREATE TABLE IF NOT EXISTS sensor_latest",
        "CREATE TABLE IF NOT EXISTS cleaning_runs",
        "CREATE TABLE IF NOT EXISTS readings_raw",
        "PRIMARY KEY ((city, neighborhood, day), ts, sensor_id)",
    ]
    for token in expected:
        assert token in cql, token


def test_seed_cql_covers_five_neighborhoods() -> None:
    cql = (ROOT / "infra/cassandra/seed.cql").read_text()
    for neighborhood in ["Centre Ville", "La Marsa", "Ariana", "Carthage", "El Manar"]:
        assert neighborhood in cql
    for sensor_id in ["CV-001", "LM-001", "AR-001", "CT-001", "EM-001"]:
        assert sensor_id in cql
