from pipeline.cleaning import clean_record, clean_records


BASE = {
    "sensor_id": "CV-001",
    "timestamp": "2026-12-21 10:00:00",
    "city": "Tunis",
    "neighborhood": "Centre Ville",
    "temperature": 25.4,
    "humidity": 60.2,
    "air_quality": 42,
    "pressure": 1012.5,
}


def test_clean_record_normalizes_valid_record() -> None:
    cleaned, issues = clean_record(BASE)
    assert issues == []
    assert cleaned is not None
    assert cleaned["timestamp"] == "2026-12-21 10:00:00"
    assert cleaned["city"] == "Tunis"
    assert cleaned["neighborhood"] == "Centre Ville"
    assert cleaned["quality_flags"] == ["ok"]
    assert cleaned["day"].isoformat() == "2026-12-21"


def test_clean_record_rejects_missing_field() -> None:
    bad = dict(BASE)
    bad.pop("pressure")
    cleaned, issues = clean_record(bad)
    assert cleaned is None
    assert any(i.startswith("missing:") for i in issues)


def test_clean_record_rejects_bad_type() -> None:
    bad = dict(BASE)
    bad["air_quality"] = "bad"
    cleaned, issues = clean_record(bad)
    assert cleaned is None
    assert "invalid:type" in issues


def test_clean_record_rejects_out_of_range() -> None:
    bad = dict(BASE)
    bad["temperature"] = 999.0
    cleaned, issues = clean_record(bad)
    assert cleaned is None
    assert "anomaly:temperature" in issues


def test_clean_record_rejects_unknown_sensor() -> None:
    bad = dict(BASE)
    bad["sensor_id"] = "XX-999"
    cleaned, issues = clean_record(bad)
    assert cleaned is None
    assert "invalid:sensor_id" in issues


def test_clean_records_dedupes_and_counts() -> None:
    dup = dict(BASE)  # same sensor_id + timestamp => duplicate
    missing = dict(BASE)
    missing["timestamp"] = "2026-12-21 10:05:00"
    missing.pop("humidity")
    bad_type = dict(BASE)
    bad_type["timestamp"] = "2026-12-21 10:10:00"
    bad_type["air_quality"] = "oops"
    out_of_range = dict(BASE)
    out_of_range["timestamp"] = "2026-12-21 10:15:00"
    out_of_range["pressure"] = 2000

    records = [BASE, dup, missing, bad_type, out_of_range]
    cleaned, raw_rows, stats = clean_records(records)

    assert len(raw_rows) == 5
    assert len(cleaned) == 1
    assert stats.raw_count == 5
    assert stats.cleaned_count == 1
    assert stats.duplicate_count == 1
    assert stats.missing_count == 1
    assert stats.invalid_count == 1
    assert stats.anomaly_count == 1
    assert stats.dropped_count == 4
