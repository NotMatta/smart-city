# Smart City IoT (Big Data project)

A simulated Smart City IoT pipeline for 5 areas in Tunis:

- Centre Ville
- La Marsa
- Ariana
- Carthage
- El Manar

## Goal

1. Generate simulated sensor readings (temperature, humidity, air quality, pressure).
2. Clean the data (deduplication, validation, anomaly handling, quality stats).
3. Store data in Cassandra (single node first, then a multi-node cluster).
4. Visualize data in a React dashboard backed by a Python (FastAPI) API.
5. Demonstrate scaling/replication with Cassandra + Docker Compose.

## Project structure

```text
smart-city/
  docker-compose.yml          # Cassandra (single node first, cluster later)
  infra/cassandra/            # CQL schema/init
  generator/                  # sensor data simulator
  pipeline/                   # cleaning + loading into Cassandra
  api/                        # FastAPI backend (dashboard API)
  dashboard/                  # React + Vite frontend
  scripts/                    # helper/demo scripts
  tests/                      # pytest (unit + integration)
  docs/                       # notes / demo script
  data/                       # local raw/cleaned outputs (gitignored)
```

## Prerequisites

- Python 3.12+ and [`uv`](https://docs.astral.sh/uv/)
- Node.js and [`pnpm`](https://pnpm.io/)
- Docker + Docker Compose

## Phase 0 (bootstrap) status

Project skeleton, Python test setup (`uv` + `pytest`), and React scaffold (`pnpm` + Vite) are in place.

## Development (initial)

Python tests:

```bash
uv run pytest
```

Dashboard (scaffold):

```bash
cd dashboard
pnpm install
pnpm dev
```

## Planned dashboard pages

1. City Overview
2. Environmental Monitoring
3. Geographic Analysis
4. Data Quality & Sensor Health
5. Cassandra Cluster Monitoring

## Notes

- This is a simulation; data is generated, not collected from real sensors.
- Commits are made phase-by-phase after tests pass and changes are reviewed.
