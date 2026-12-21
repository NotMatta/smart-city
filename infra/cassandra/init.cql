-- Smart City IoT schema (single-node dev; RF increased in scaling phase)
CREATE KEYSPACE IF NOT EXISTS smart_city
WITH replication = {'class': 'SimpleStrategy', 'replication_factor': 1};

USE smart_city;

-- Sensor registry (supports overview, map, active/inactive)
CREATE TABLE IF NOT EXISTS sensors (
    city text,
    neighborhood text,
    sensor_id text,
    latitude double,
    longitude double,
    status text,
    PRIMARY KEY ((city), neighborhood, sensor_id)
);

-- Main time-series readings (supports environmental monitoring filters)
CREATE TABLE IF NOT EXISTS readings_by_neighborhood (
    city text,
    neighborhood text,
    day date,
    ts timestamp,
    sensor_id text,
    temperature double,
    humidity double,
    air_quality int,
    pressure double,
    quality_flags set<text>,
    ingested_at timestamp,
    PRIMARY KEY ((city, neighborhood, day), ts, sensor_id)
) WITH CLUSTERING ORDER BY (ts DESC, sensor_id ASC);

-- Latest reading per sensor (supports active/inactive + latest cards)
CREATE TABLE IF NOT EXISTS sensor_latest (
    city text,
    sensor_id text,
    neighborhood text,
    last_ts timestamp,
    temperature double,
    humidity double,
    air_quality int,
    pressure double,
    PRIMARY KEY ((city), sensor_id)
);

-- Cleaning/load run stats (supports Data Quality page)
CREATE TABLE IF NOT EXISTS cleaning_runs (
    run_id uuid,
    started_at timestamp,
    finished_at timestamp,
    source text,
    raw_count int,
    cleaned_count int,
    inserted_count int,
    duplicate_count int,
    missing_count int,
    invalid_count int,
    anomaly_count int,
    notes text,
    PRIMARY KEY ((run_id))
);

-- Optional raw landing table (kept for raw-vs-cleaned traceability)
CREATE TABLE IF NOT EXISTS readings_raw (
    city text,
    neighborhood text,
    day date,
    ts timestamp,
    sensor_id text,
    temperature double,
    humidity double,
    air_quality int,
    pressure double,
    ingest_run_id uuid,
    PRIMARY KEY ((city, neighborhood, day), ts, sensor_id)
);
