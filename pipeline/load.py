from __future__ import annotations

import argparse
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from cassandra.cluster import Cluster

from pipeline.cleaning import clean_records


def read_json_lines(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rows.append(json.loads(line))
    return rows


def _parse_ts(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(value, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc) if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def load_to_cassandra(
    *,
    host: str | list[str] = "127.0.0.1",
    hosts: list[str] | str | None = None,
    port: int,
    keyspace: str,
    records: list[dict[str, Any]],
    source: str,
) -> dict[str, Any]:
    cleaned, raw_rows, stats = clean_records(records)
    run_id = uuid.uuid4()
    started_at = datetime.now(timezone.utc)
    inserted = 0

    if isinstance(hosts, str):
        contact_points = [h.strip() for h in hosts.split(",") if h.strip()]
    elif hosts:
        contact_points = list(hosts)
    elif isinstance(host, str):
        contact_points = [h.strip() for h in host.split(",") if h.strip()]
    else:
        contact_points = list(host)
    cluster = Cluster(contact_points, port=port)
    session = cluster.connect(keyspace)
    try:
        insert_clean = session.prepare(
            """
            INSERT INTO readings_by_neighborhood (
                city, neighborhood, day, ts, sensor_id, temperature, humidity, air_quality, pressure, quality_flags, ingested_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
        )
        insert_latest = session.prepare(
            """
            INSERT INTO sensor_latest (
                city, sensor_id, neighborhood, last_ts, temperature, humidity, air_quality, pressure
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """
        )
        insert_raw = session.prepare(
            """
            INSERT INTO readings_raw (
                city, neighborhood, day, ts, sensor_id, temperature, humidity, air_quality, pressure, ingest_run_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
        )
        insert_run = session.prepare(
            """
            INSERT INTO cleaning_runs (
                run_id, started_at, finished_at, source, raw_count, cleaned_count, inserted_count,
                duplicate_count, missing_count, invalid_count, anomaly_count, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
        )

        ingested_at = datetime.now(timezone.utc)
        # store raw best-effort (only rows with required identity/timestamp shape)
        for r in raw_rows:
            ts = _parse_ts(r.get("timestamp"))
            if ts is None:
                continue
            neighborhood = r.get("neighborhood")
            sensor_id = r.get("sensor_id")
            city = r.get("city", "Tunis")
            if not isinstance(neighborhood, str) or not isinstance(sensor_id, str) or not isinstance(city, str):
                continue
            # store numeric-ish values when possible; else nulls
            def _num(v):
                return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None
            def _int(v):
                return int(v) if isinstance(v, int) and not isinstance(v, bool) else None
            session.execute(
                insert_raw.bind(
                    (
                        city,
                        neighborhood,
                        ts.date(),
                        ts,
                        sensor_id,
                        _num(r.get("temperature")),
                        _num(r.get("humidity")),
                        _int(r.get("air_quality")),
                        _num(r.get("pressure")),
                        run_id,
                    )
                )
            )

        for row in cleaned:
            session.execute(
                insert_clean.bind(
                    (
                        row["city"],
                        row["neighborhood"],
                        row["day"],
                        row["ts"],
                        row["sensor_id"],
                        row["temperature"],
                        row["humidity"],
                        row["air_quality"],
                        row["pressure"],
                        set(row["quality_flags"]),
                        ingested_at,
                    )
                )
            )
            session.execute(
                insert_latest.bind(
                    (
                        row["city"],
                        row["sensor_id"],
                        row["neighborhood"],
                        row["ts"],
                        row["temperature"],
                        row["humidity"],
                        row["air_quality"],
                        row["pressure"],
                    )
                )
            )
            inserted += 1

        finished_at = datetime.now(timezone.utc)
        session.execute(
            insert_run.bind(
                (
                    run_id,
                    started_at,
                    finished_at,
                    source,
                    stats.raw_count,
                    stats.cleaned_count,
                    inserted,
                    stats.duplicate_count,
                    stats.missing_count,
                    stats.invalid_count,
                    stats.anomaly_count,
                    "; ".join(stats.notes) if stats.notes else None,
                )
            )
        )
    finally:
        cluster.shutdown()

    return {
        "run_id": str(run_id),
        "source": source,
        "raw_count": stats.raw_count,
        "cleaned_count": stats.cleaned_count,
        "inserted_count": inserted,
        "duplicate_count": stats.duplicate_count,
        "missing_count": stats.missing_count,
        "invalid_count": stats.invalid_count,
        "anomaly_count": stats.anomaly_count,
        "dropped_count": stats.dropped_count,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Clean and load JSONL sensor readings into Cassandra")
    parser.add_argument("--input", required=True, help="Input JSONL file")
    parser.add_argument("--hosts", default="127.0.0.1", help="Comma-separated Cassandra contact points")
    parser.add_argument("--port", type=int, default=9042)
    parser.add_argument("--keyspace", default="smart_city")
    parser.add_argument("--report-out", default=None, help="Optional path to write JSON report")
    args = parser.parse_args(argv)

    records = read_json_lines(Path(args.input))
    report = load_to_cassandra(
        hosts=args.hosts,
        port=args.port,
        keyspace=args.keyspace,
        records=records,
        source=args.input,
    )
    print(json.dumps(report, indent=2))
    if args.report_out:
        Path(args.report_out).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
