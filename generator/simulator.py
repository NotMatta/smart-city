from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Iterator

from generator.config import CITY, NEIGHBORHOODS, NEIGHBORHOOD_PROFILES, SENSORS_BY_NEIGHBORHOOD


@dataclass(frozen=True)
class GeneratorConfig:
    start: datetime
    interval_seconds: int = 300
    count_per_sensor: int = 1
    seed: int | None = None
    anomaly_rate: float = 0.0  # 0..1


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def _iso(ts: datetime) -> str:
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    return ts.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _base_reading(rng: random.Random, neighborhood: str, sensor_id: str, ts: datetime) -> dict:
    profile = NEIGHBORHOOD_PROFILES[neighborhood]
    # Simple daily pattern + small noise
    hour = ts.hour + ts.minute / 60
    temp_wave = 4.0 * __import__("math").sin((hour - 6) / 24 * 2 * __import__("math").pi)
    humidity_wave = -6.0 * __import__("math").sin((hour - 6) / 24 * 2 * __import__("math").pi)

    temperature = profile["temperature"] + temp_wave + rng.uniform(-1.2, 1.2)
    humidity = profile["humidity"] + humidity_wave + rng.uniform(-3.0, 3.0)
    air_quality = profile["air_quality"] + rng.uniform(-8.0, 8.0) + (6.0 if 7 <= hour <= 10 else 0.0)
    pressure = profile["pressure"] + rng.uniform(-2.0, 2.0)

    return {
        "sensor_id": sensor_id,
        "timestamp": _iso(ts),
        "city": CITY,
        "neighborhood": neighborhood,
        "temperature": round(_clamp(temperature, -10.0, 55.0), 2),
        "humidity": round(_clamp(humidity, 0.0, 100.0), 2),
        "air_quality": int(round(_clamp(air_quality, 0.0, 500.0))),
        "pressure": round(_clamp(pressure, 950.0, 1050.0), 2),
    }


def _inject_anomaly(rng: random.Random, reading: dict) -> dict:
    """Return a deliberately bad reading (for cleaning demo)."""
    bad = dict(reading)
    choice = rng.choice(["temp_high", "humidity_negative", "missing_field", "bad_type", "duplicate_marker"])
    if choice == "temp_high":
        bad["temperature"] = 999.0
    elif choice == "humidity_negative":
        bad["humidity"] = -5.0
    elif choice == "missing_field":
        bad.pop("pressure")
    elif choice == "bad_type":
        bad["air_quality"] = "bad"
    # duplicate_marker is handled by caller (emit same record twice)
    bad["_anomaly"] = choice
    return bad


def generate_readings(config: GeneratorConfig) -> Iterator[dict]:
    rng = random.Random(config.seed)
    ts = config.start
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    for _ in range(config.count_per_sensor):
        for neighborhood in NEIGHBORHOODS:
            for sensor_id in SENSORS_BY_NEIGHBORHOOD[neighborhood]:
                reading = _base_reading(rng, neighborhood, sensor_id, ts)
                inject = config.anomaly_rate > 0 and rng.random() < config.anomaly_rate
                if inject:
                    bad = _inject_anomaly(rng, reading)
                    marker = bad.pop("_anomaly", None)
                    yield bad
                    # for duplicate_marker, emit the original as a duplicate after
                    if marker == "duplicate_marker":
                        yield dict(reading)
                else:
                    yield reading
        ts = ts + timedelta(seconds=config.interval_seconds)


def run_live(config: GeneratorConfig, limit: int | None = None) -> Iterator[dict]:
    """Live mode: generate one tick per interval, sleeping between ticks."""
    rng = random.Random(config.seed)
    ts = config.start if config.start else datetime.now(timezone.utc)
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    emitted = 0
    while limit is None or emitted < limit:
        for neighborhood in NEIGHBORHOODS:
            for sensor_id in SENSORS_BY_NEIGHBORHOOD[neighborhood]:
                reading = _base_reading(rng, neighborhood, sensor_id, ts)
                if config.anomaly_rate > 0 and rng.random() < config.anomaly_rate:
                    bad = _inject_anomaly(rng, reading)
                    bad.pop("_anomaly", None)
                    yield bad
                else:
                    yield reading
                emitted += 1
                if limit is not None and emitted >= limit:
                    return
        ts = ts + timedelta(seconds=config.interval_seconds)
        if limit is None or emitted < limit:
            time.sleep(config.interval_seconds)


def _parse_dt(value: str) -> datetime:
    # Accept "YYYY-MM-DD HH:MM:SS" or ISO
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%S%z"):
        try:
            dt = datetime.strptime(value, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc)
        except ValueError:
            continue
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate simulated smart-city sensor readings")
    parser.add_argument("--mode", choices=["batch", "live"], default="batch")
    parser.add_argument("--start", default="2026-12-21 10:00:00", help="Start timestamp (UTC)")
    parser.add_argument("--interval-seconds", type=int, default=300)
    parser.add_argument("--count-per-sensor", type=int, default=1, help="Batch: readings per sensor")
    parser.add_argument("--limit", type=int, default=None, help="Live: max readings to emit (default: infinite)")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--anomaly-rate", type=float, default=0.0, help="0..1 probability per reading")
    parser.add_argument("--output", default="-", help="Output file (JSON lines) or '-' for stdout")
    args = parser.parse_args(argv)

    if not (0.0 <= args.anomaly_rate <= 1.0):
        parser.error("--anomaly-rate must be between 0 and 1")
    if args.interval_seconds <= 0:
        parser.error("--interval-seconds must be > 0")
    if args.count_per_sensor <= 0:
        parser.error("--count-per-sensor must be > 0")

    config = GeneratorConfig(
        start=_parse_dt(args.start),
        interval_seconds=args.interval_seconds,
        count_per_sensor=args.count_per_sensor,
        seed=args.seed,
        anomaly_rate=args.anomaly_rate,
    )

    stream = generate_readings(config) if args.mode == "batch" else run_live(config, limit=args.limit)
    out = sys.stdout if args.output == "-" else open(args.output, "w", encoding="utf-8")
    try:
        for record in stream:
            out.write(json.dumps(record, ensure_ascii=False) + "\n")
            out.flush()
    except BrokenPipeError:
        # Allow piping to tools like `head` without shutdown flush noise.
        try:
            devnull = os.open(os.devnull, os.O_WRONLY)
            os.dup2(devnull, sys.stdout.fileno())
            os.close(devnull)
        except Exception:
            pass
        return 0
    finally:
        if out is not sys.stdout:
            out.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
