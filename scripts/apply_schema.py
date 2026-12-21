#!/usr/bin/env python3
"""Apply CQL schema/seed files to Cassandra.

Usage:
  uv run python scripts/apply_schema.py
  uv run python scripts/apply_schema.py --host 127.0.0.1 --port 9042
"""

from __future__ import annotations

import argparse
from pathlib import Path

from cassandra.cluster import Cluster


ROOT = Path(__file__).resolve().parents[1]


def split_cql(statements: str) -> list[str]:
    """Split a CQL file into executable statements.

    Removes full-line and inline `--` comments before splitting on semicolons.
    """
    cleaned_lines: list[str] = []
    for line in statements.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("--"):
            continue
        # drop inline comments
        if "--" in line:
            line = line.split("--", 1)[0].rstrip()
        if line.strip():
            cleaned_lines.append(line)
    cleaned = "\n".join(cleaned_lines)
    return [stmt.strip() for stmt in cleaned.split(";") if stmt.strip()]


def run_cql_file(session, path: Path) -> None:
    statements = split_cql(path.read_text())
    for stmt in statements:
        session.execute(stmt)
    print(f"applied {path.relative_to(ROOT)} ({len(statements)} statements)")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--hosts", default="127.0.0.1", help="Comma-separated contact points")
    parser.add_argument("--port", type=int, default=9042)
    parser.add_argument("--schema", default="infra/cassandra/init.cql", help="Schema CQL file (relative to repo root)")
    parser.add_argument("--seed", default="infra/cassandra/seed.cql", help="Seed CQL file (relative to repo root)")
    args = parser.parse_args()

    hosts = [h.strip() for h in args.hosts.split(",") if h.strip()]
    cluster = Cluster(hosts, port=args.port)
    session = cluster.connect()
    try:
        run_cql_file(session, ROOT / args.schema)
        run_cql_file(session, ROOT / args.seed)
    finally:
        cluster.shutdown()


if __name__ == "__main__":
    main()
