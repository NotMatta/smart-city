#!/usr/bin/env bash
set -euo pipefail

# Demo helper for Cassandra scaling/failure scenario.
# Usage:
#   ./scripts/cluster_demo.sh up
#   ./scripts/cluster_demo.sh status
#   ./scripts/cluster_demo.sh init
#   ./scripts/cluster_demo.sh load
#   ./scripts/cluster_demo.sh failover
#   ./scripts/cluster_demo.sh down

COMPOSE_FILE=${COMPOSE_FILE:-docker-compose.cluster.yml}
KEYSPACE=${KEYSPACE:-smart_city}

cmd=${1:-help}

case "$cmd" in
  up)
    docker compose -f "$COMPOSE_FILE" up -d
    echo "Waiting for nodes (healthchecks)..."
    docker compose -f "$COMPOSE_FILE" ps
    ;;
  status)
    docker exec cassandra-1 nodetool status
    echo
    docker exec cassandra-1 nodetool describecluster | sed -n '1,40p'
    echo
    docker exec cassandra-1 cqlsh -e "DESCRIBE KEYSPACE ${KEYSPACE};" || true
    ;;
  init)
    uv run python scripts/apply_schema.py --hosts 127.0.0.1 --port 9042 --schema infra/cassandra/init_cluster.cql --seed infra/cassandra/seed.cql
    ;;
  load)
    uv run python -m scripts.cli demo-data --hosts 127.0.0.1,127.0.0.1,127.0.0.1 --port 9042 --start "2026-12-21 00:00:00" --interval-seconds 3600 --count-per-sensor 24 --seed 42 --anomaly-rate 0.2 --output data/raw/cluster_demo.jsonl --report-out data/cleaned/cluster_demo_report.json
    ;;
  query)
    echo "--- query from node 1 ---"
    docker exec cassandra-1 cqlsh -e "SELECT neighborhood, count(*) FROM ${KEYSPACE}.readings_by_neighborhood WHERE city='Tunis' AND neighborhood='Centre Ville' AND day='2026-12-21';"
    echo "--- query from node 2 ---"
    docker exec cassandra-2 cqlsh -e "SELECT neighborhood, count(*) FROM ${KEYSPACE}.readings_by_neighborhood WHERE city='Tunis' AND neighborhood='Centre Ville' AND day='2026-12-21';"
    ;;
  failover)
    echo "Stopping cassandra-3..."
    docker stop cassandra-3
    sleep 5
    docker exec cassandra-1 nodetool status || true
    echo "Reading through node 1 while node 3 is down..."
    docker exec cassandra-1 cqlsh -e "CONSISTENCY ONE; SELECT count(*) FROM ${KEYSPACE}.sensors WHERE city='Tunis';"
    echo "Starting cassandra-3..."
    docker start cassandra-3
    echo "Waiting for node 3 to rejoin..."
    sleep 30
    docker exec cassandra-1 nodetool status
    ;;
  down)
    docker compose -f "$COMPOSE_FILE" down
    ;;
  *)
    echo "Usage: $0 {up|status|init|load|query|failover|down}"
    exit 1
    ;;
esac
