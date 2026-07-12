"""Tests for clean and quality transforms (fixture-based, no live API)."""

from pathlib import Path

import pandas as pd

from exo_registry.db import connection, init_database
from exo_registry.ingest.base import (
    FetchResult,
    SeriesRef,
    make_download_id,
    utc_now,
    write_raw_artifact,
)
from exo_registry.ingest.fred import parse_fred_observations
from exo_registry.registry import seed_registry
from exo_registry.transform.clean import clean_series, observations_from_fred_payload
from exo_registry.transform.quality import (
    check_abnormal_jumps,
    check_duplicate_dates,
    check_frequency_gaps,
    check_missing_values,
    run_quality_checks,
)


SAMPLE_FRED_PAYLOAD = {
    "series": {"seriess": [{"id": "CPIAUCSL", "title": "CPI"}]},
    "observations": {
        "observations": [
            {"date": "2020-01-01", "value": "100.0"},
            {"date": "2020-02-01", "value": "101.0"},
            {"date": "2020-03-01", "value": "."},
            {"date": "2020-04-01", "value": "150.0"},
            {"date": "2020-06-01", "value": "151.0"},
        ]
    },
}


def test_parse_fred_observations():
    rows = parse_fred_observations(SAMPLE_FRED_PAYLOAD)
    assert len(rows) == 5


def test_observations_from_fred_payload():
    df = observations_from_fred_payload(SAMPLE_FRED_PAYLOAD)
    assert list(df.columns) == ["obs_date", "value"]
    assert df.loc[2, "value"] != df.loc[2, "value"] or pd.isna(df.loc[2, "value"])
    assert float(df.loc[0, "value"]) == 100.0


def test_quality_helpers():
    df = observations_from_fred_payload(SAMPLE_FRED_PAYLOAD)
    missing = check_missing_values("FRED_CPIAUCSL", df)
    assert missing and missing[0]["check_type"] == "missing_values"

    dup = pd.DataFrame(
        {"obs_date": ["2020-01-01", "2020-01-01"], "value": [1.0, 2.0]}
    )
    assert check_duplicate_dates("X", dup)

    gaps = check_frequency_gaps("FRED_CPIAUCSL", df, "Monthly")
    assert gaps

    jumps = check_abnormal_jumps("FRED_CPIAUCSL", df, threshold=0.20)
    assert jumps


def test_clean_and_quality_pipeline(tmp_path: Path):
    db_path = tmp_path / "test.duckdb"
    raw_root = tmp_path / "raw"
    init_database(db_path)
    seed_registry(db_path=db_path)

    series = SeriesRef(
        series_id="FRED_CPIAUCSL",
        source_id="FRED",
        provider_series_id="CPIAUCSL",
        frequency="Monthly",
        series_name="CPI",
    )
    result = FetchResult(
        series=series,
        payload=SAMPLE_FRED_PAYLOAD,
        api_call="https://example.test/fred",
    )
    downloaded_at = utc_now()
    download_id = make_download_id()
    stored = write_raw_artifact(
        result,
        download_id=download_id,
        downloaded_at=downloaded_at,
        raw_root=raw_root,
    )

    with connection(db_path) as con:
        con.execute(
            """
            INSERT INTO exo_download_log (
                download_id, series_id, source_id, api_call, raw_path,
                downloaded_at, status, message
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                stored.download_id,
                stored.series_id,
                stored.source_id,
                stored.api_call,
                stored.raw_path,
                stored.downloaded_at,
                stored.status,
                stored.message,
            ],
        )

    cleaned = clean_series("FRED_CPIAUCSL", db_path=db_path, download_id=download_id)
    assert cleaned["rows"] == 5
    assert cleaned["missing_values"] == 1

    flags = run_quality_checks("FRED_CPIAUCSL", db_path=db_path, download_id=download_id)
    check_types = {f["check_type"] for f in flags}
    assert "missing_values" in check_types
    assert "frequency_gaps" in check_types
