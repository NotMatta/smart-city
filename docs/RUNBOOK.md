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

## 8) Scaling demo (Cassandra cluster)

Use the cluster compose file (3 nodes, RF=3 demo schema):

```bash
docker compose -f docker-compose.cluster.yml up -d
docker compose -f docker-compose.cluster.yml ps
```

Wait for nodes to become healthy, then apply the cluster schema (NetworkTopologyStrategy, RF=3) + seed:

```bash
uv run python scripts/apply_schema.py --hosts 127.0.0.1 --port 9042 --schema infra/cassandra/init_cluster.cql --seed infra/cassandra/seed.cql
```

Check cluster status:

```bash
docker exec cassandra-1 nodetool status
```

Load demo data (all neighborhoods, includes dirty records for cleaning demo):

```bash
uv run python -m scripts.cli demo-data   --hosts 127.0.0.1,127.0.0.1,127.0.0.1   --start "2026-12-21 00:00:00"   --interval-seconds 3600   --count-per-sensor 24   --seed 42   --anomaly-rate 0.2   --output data/raw/cluster_demo.jsonl   --report-out data/cleaned/cluster_demo_report.json
```

Cross-node query proof (read from another node):

```bash
docker exec cassandra-2 cqlsh -e "SELECT neighborhood, count(*) FROM smart_city.readings_by_neighborhood WHERE city='Tunis' AND neighborhood='Centre Ville' AND day='2026-12-21';"
```

Failure/recovery demo:

```bash
docker stop cassandra-3
docker exec cassandra-1 nodetool status
docker exec cassandra-1 cqlsh -e "CONSISTENCY ONE; SELECT count(*) FROM smart_city.sensors WHERE city='Tunis';"
docker start cassandra-3
```

API against cluster (comma-separated contact points):

```bash
export CASSANDRA_HOSTS=127.0.0.1,127.0.0.1,127.0.0.1
uv run uvicorn api.main:app --reload --port 8000
```

Helper script (optional):

```bash
./scripts/cluster_demo.sh up
./scripts/cluster_demo.sh init
./scripts/cluster_demo.sh load
./scripts/cluster_demo.sh query
./scripts/cluster_demo.sh failover
```
