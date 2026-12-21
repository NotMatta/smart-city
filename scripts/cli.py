#!/usr/bin/env python3
"""Demo CLI for the Smart City project.

Commands are designed for local demo/scaling workflows:
- clear-db: truncate data tables (keeps schema)
- generate: generate JSONL readings (optionally include dirty records)
- load: clean+load JSONL into Cassandra
- demo-data: generate dirty demo data and load it in one step
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cassandra.cluster import Cluster

from generator.simulator import GeneratorConfig, _parse_dt, generate_readings
from pipeline.load import load_to_cassandra, read_json_lines


DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 9042
DEFAULT_KEYSPACE = "smart_city"
DATA_TABLES = ["readings_by_neighborhood", "readings_raw", "sensor_latest", "cleaning_runs"]


def _parse_hosts(hosts: str) -> list[str]:
    return [h.strip() for h in hosts.split(",") if h.strip()]


def _connect(hosts: str, port: int, keyspace: str | None = None):
    cluster = Cluster(_parse_hosts(hosts), port=port)
    session = cluster.connect(keyspace) if keyspace else cluster.connect()
    return cluster, session


def cmd_clear_db(args: argparse.Namespace) -> int:
    cluster, session = _connect(args.hosts, args.port, args.keyspace)
    try:
        for table in DATA_TABLES:
            session.execute(f"TRUNCATE {table}")
            print(f"truncated {args.keyspace}.{table}")
    finally:
        cluster.shutdown()
    print("database data cleared (schema kept)")
    return 0


def cmd_generate(args: argparse.Namespace) -> int:
    config = GeneratorConfig(
        start=_parse_dt(args.start),
        interval_seconds=args.interval_seconds,
        count_per_sensor=args.count_per_sensor,
        seed=args.seed,
        anomaly_rate=args.anomaly_rate,
    )
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with out_path.open("w", encoding="utf-8") as f:
        for record in generate_readings(config):
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
            count += 1
    print(
        json.dumps(
            {
                "output": str(out_path),
                "records": count,
                "count_per_sensor": args.count_per_sensor,
                "interval_seconds": args.interval_seconds,
                "anomaly_rate": args.anomaly_rate,
                "seed": args.seed,
                "start": args.start,
            },
            indent=2,
        )
    )
    return 0


def cmd_load(args: argparse.Namespace) -> int:
    records = read_json_lines(Path(args.input))
    report = load_to_cassandra(
        hosts=_parse_hosts(args.hosts),
        port=args.port,
        keyspace=args.keyspace,
        records=records,
        source=args.input,
    )
    print(json.dumps(report, indent=2))
    if args.report_out:
        report_path = Path(args.report_out)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"report written to {report_path}")
    return 0


def cmd_demo_data(args: argparse.Namespace) -> int:
    """Generate dirty data for all 5 neighborhoods and load it."""
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    config = GeneratorConfig(
        start=_parse_dt(args.start),
        interval_seconds=args.interval_seconds,
        count_per_sensor=args.count_per_sensor,
        seed=args.seed,
        anomaly_rate=args.anomaly_rate,
    )
    records = list(generate_readings(config))
    with out_path.open("w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    report = load_to_cassandra(
        hosts=_parse_hosts(args.hosts),
        port=args.port,
        keyspace=args.keyspace,
        records=records,
        source=f"demo-data:{out_path}",
    )
    result = {
        "generated_file": str(out_path),
        "generated_records": len(records),
        "anomaly_rate": args.anomaly_rate,
        "seed": args.seed,
        "report": report,
    }
    print(json.dumps(result, indent=2))
    if args.report_out:
        report_path = Path(args.report_out)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(f"report written to {report_path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Smart City demo CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_clear = sub.add_parser("clear-db", help="Truncate data tables (keeps schema)")
    p_clear.add_argument("--hosts", default=DEFAULT_HOST, help="Comma-separated contact points (works for clusters)")
    p_clear.add_argument("--port", type=int, default=DEFAULT_PORT)
    p_clear.add_argument("--keyspace", default=DEFAULT_KEYSPACE)
    p_clear.set_defaults(func=cmd_clear_db)

    p_gen = sub.add_parser("generate", help="Generate sensor data JSONL")
    p_gen.add_argument("--output", default="data/raw/readings.jsonl")
    p_gen.add_argument("--start", default="2026-12-21 00:00:00")
    p_gen.add_argument("--interval-seconds", type=int, default=300)
    p_gen.add_argument("--count-per-sensor", type=int, default=24)
    p_gen.add_argument("--seed", type=int, default=42)
    p_gen.add_argument("--anomaly-rate", type=float, default=0.0)
    p_gen.set_defaults(func=cmd_generate)

    p_load = sub.add_parser("load", help="Clean and load JSONL into Cassandra")
    p_load.add_argument("--input", required=True)
    p_load.add_argument("--hosts", default=DEFAULT_HOST, help="Comma-separated contact points (works for clusters)")
    p_load.add_argument("--port", type=int, default=DEFAULT_PORT)
    p_load.add_argument("--keyspace", default=DEFAULT_KEYSPACE)
    p_load.add_argument("--report-out", default=None)
    p_load.set_defaults(func=cmd_load)

    p_demo = sub.add_parser("demo-data", help="Generate dirty demo data for all neighborhoods and load it")
    p_demo.add_argument("--output", default="data/raw/demo_dirty.jsonl")
    p_demo.add_argument("--start", default="2026-12-21 00:00:00")
    p_demo.add_argument("--interval-seconds", type=int, default=3600)
    p_demo.add_argument("--count-per-sensor", type=int, default=24)
    p_demo.add_argument("--seed", type=int, default=42)
    p_demo.add_argument("--anomaly-rate", type=float, default=0.15)
    p_demo.add_argument("--hosts", default=DEFAULT_HOST, help="Comma-separated contact points (works for clusters)")
    p_demo.add_argument("--port", type=int, default=DEFAULT_PORT)
    p_demo.add_argument("--keyspace", default=DEFAULT_KEYSPACE)
    p_demo.add_argument("--report-out", default="data/cleaned/demo_report.json")
    p_demo.set_defaults(func=cmd_demo_data)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
