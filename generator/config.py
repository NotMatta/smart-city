from __future__ import annotations

CITY = "Tunis"

NEIGHBORHOODS: list[str] = [
    "Centre Ville",
    "La Marsa",
    "Ariana",
    "Carthage",
    "El Manar",
]

# Stable sensor IDs per neighborhood (aligned with infra/cassandra/seed.cql)
SENSORS_BY_NEIGHBORHOOD: dict[str, list[str]] = {
    "Centre Ville": ["CV-001", "CV-002", "CV-003"],
    "La Marsa": ["LM-001", "LM-002", "LM-003"],
    "Ariana": ["AR-001", "AR-002", "AR-003"],
    "Carthage": ["CT-001", "CT-002", "CT-003"],
    "El Manar": ["EM-001", "EM-002", "EM-003"],
}

# Realistic-ish baselines per neighborhood (for simulation variety)
NEIGHBORHOOD_PROFILES: dict[str, dict[str, float]] = {
    "Centre Ville": {"temperature": 26.0, "humidity": 58.0, "air_quality": 55.0, "pressure": 1012.0},
    "La Marsa": {"temperature": 24.5, "humidity": 65.0, "air_quality": 35.0, "pressure": 1013.0},
    "Ariana": {"temperature": 27.0, "humidity": 52.0, "air_quality": 60.0, "pressure": 1011.5},
    "Carthage": {"temperature": 24.0, "humidity": 66.0, "air_quality": 30.0, "pressure": 1013.2},
    "El Manar": {"temperature": 25.5, "humidity": 56.0, "air_quality": 45.0, "pressure": 1012.3},
}

METRIC_RANGES = {
    "temperature": (-10.0, 55.0),
    "humidity": (0.0, 100.0),
    "air_quality": (0, 500),
    "pressure": (950.0, 1050.0),
}
