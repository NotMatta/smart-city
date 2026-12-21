# Smart City Run/Setup Guide

This guide covers local setup, running the full pipeline, demo CLI commands, and the scaling demo workflow.

## Prerequisites

- Python 3.12+ with [`uv`](https://docs.astral.sh/uv/)
- Node.js with [`pnpm`](https://pnpm.io/)
- Docker + Docker Compose

## 1) Install dependencies

From the project root:

```bash
uv sync
cd dashboard && pnpm install
```

## 2) Start Cassandra (single node)

```bash
docker compose up -d
docker compose ps
```

Wait until Cassandra is healthy, then apply schema + seed:

```bash
uv run python scripts/apply_schema.py
```

This creates the `smart_city` keyspace/tables and seeds 15 sensors across the 5 Tunis neighborhoods.

## 3) Run the API

```bash
uv run uvicorn api.main:app --reload --port 8000
```

API base URL: `http://127.0.0.1:8000`

Useful endpoints:
- `/health`
- `/stats/overview`
- `/sensors`
- `/readings?neighborhood=Centre%20Ville&day=2026-12-21`
- `/analytics/neighborhoods?day=2026-12-21`
- `/quality/latest`
- `/cluster/status`

## 4) Run the dashboard

In another terminal:

```bash
cd dashboard
pnpm dev
```

Dashboard URL: `http://localhost:5173`

The dashboard uses `VITE_API_BASE` (default: `http://127.0.0.1:8000`). You can copy:

```bash
cp dashboard/.env.example dashboard/.env
```

## 5) Demo CLI commands (recommended for presentation)

The CLI is designed to make the demo repeatable.

### Clear database data (keeps schema)

```bash
uv run python -m scripts.cli clear-db
```

Optional (for clusters / non-default host):

```bash
uv run python -m scripts.cli clear-db --hosts 127.0.0.1 --port 9042 --keyspace smart_city
```

### Generate + clean + load dirty demo data (all 5 neighborhoods)

This generates data for all 5 Tunis neighborhoods (3 sensors each), injects some bad records (duplicates/missing/invalid/out-of-range depending on generated cases), then loads cleaned data into Cassandra and stores cleaning stats.

```bash
uv run python -m scripts.cli demo-data \
  --start "2026-12-21 00:00:00" \
  --interval-seconds 3600 \
  --count-per-sensor 24 \
  --seed 42 \
  --anomaly-rate 0.2 \
  --output data/raw/demo_dirty.jsonl \
  --report-out data/cleaned/demo_dirty_report.json
```

What to show after this:
- Dashboard **Data Quality & Sensor Health** page (raw vs cleaned/duplicates/missing/invalid/anomalies)
- Dashboard **Environmental Monitoring** / **Geographic Analysis** pages (use date `2026-12-21`)

### Generate only (JSONL)

```bash
uv run python -m scripts.cli generate \
  --start "2026-12-21 00:00:00" \
  --interval-seconds 3600 \
  --count-per-sensor 24 \
  --seed 42 \
  --anomaly-rate 0.2 \
  --output data/raw/demo_dirty.jsonl
```

### Load only (clean + insert + write cleaning run stats)

```bash
uv run python -m scripts.cli load \
  --input data/raw/demo_dirty.jsonl \
  --report-out data/cleaned/demo_dirty_report.json
```

## 6) Useful manual commands

Generate raw data directly with generator:

```bash
uv run python -m generator.simulator --mode batch --count-per-sensor 24 --interval-seconds 3600 --seed 42 --anomaly-rate 0.2 --output data/raw/readings.jsonl
```

Load a file directly with the pipeline loader:

```bash
uv run python -m pipeline.load --input data/raw/readings.jsonl --hosts 127.0.0.1 --port 9042 --keyspace smart_city
```

## 7) Tests

Python tests (unit + integration; integration expects Cassandra running):

```bash
uv run pytest -q
```

Frontend tests/build:

```bash
cd dashboard
pnpm test
pnpm build
```

## 8) Scaling demo (Phase 6+)

For cluster demos, the CLI/API support comma-separated Cassandra contact points:

```bash
uv run python -m scripts.cli clear-db --hosts 127.0.0.1,127.0.0.2,127.0.0.3
uv run python -m scripts.cli demo-data --hosts 127.0.0.1,127.0.0.2,127.0.0.3
```

API env var for cluster contact points:

```bash
export CASSANDRA_HOSTS=127.0.0.1,127.0.0.2,127.0.0.3
```

(Phase 6 will add the multi-node `docker-compose` cluster and the failure/recovery demo steps.)
