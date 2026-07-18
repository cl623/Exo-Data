"""Tests for offline sample-database construction."""

from pathlib import Path

import pytest

from exo_registry.config import FIXTURES_DIR
from exo_registry.db import connection
from exo_registry.sample import (
    FixtureAdapter,
    build_sample_database,
    discover_fred_fixtures,
    load_fixture_payload,
)
from exo_registry.summary import series_summary


def test_discover_and_load_committed_fixtures():
    fixtures = discover_fred_fixtures()
    assert fixtures, "Expected committed FRED fixtures under data/fixtures/fred"
    assert all(path.name.startswith("FRED_") for path in fixtures)

    payload = load_fixture_payload(fixtures[0])
    assert "observations" in payload
    assert payload["observations"]["observations"]


def test_fixture_adapter_fetch():
    path = FIXTURES_DIR / "fred" / "FRED_UNRATE.json"
    payload = load_fixture_payload(path)
    adapter = FixtureAdapter(payload, fixture_path=path)
    from exo_registry.ingest.base import SeriesRef

    result = adapter.fetch(
        SeriesRef(
            series_id="FRED_UNRATE",
            source_id="FRED",
            provider_series_id="UNRATE",
            frequency="Monthly",
        )
    )
    assert result.api_call.startswith("fixture://")
    assert result.metadata["fixture"] is True
    assert result.metadata["observation_count"] == 18


def test_build_sample_database(tmp_path: Path):
    db_path = tmp_path / "sample.duckdb"
    raw_root = tmp_path / "raw"
    result = build_sample_database(db_path=db_path, raw_root=raw_root)

    assert Path(result["db_path"]).exists()
    assert result["seeded_sources"] == 5
    assert result["seeded_series"] == 18
    assert len(result["fixture_series"]) >= 4
    assert result["counts"]["observations"] > 0
    assert result["counts"]["downloads"] == len(result["fixture_series"])
    assert result["counts"]["quality_flags"] > 0

    cpi = next(item for item in result["fixture_series"] if item["series_id"] == "FRED_CPIAUCSL")
    assert cpi["missing_values"] == 1
    assert "missing_values" in cpi["check_types"]
    assert "frequency_gaps" in cpi["check_types"]
    assert "abnormal_jumps" in cpi["check_types"]

    unrate = next(item for item in result["fixture_series"] if item["series_id"] == "FRED_UNRATE")
    assert unrate["missing_values"] == 0

    summary = series_summary("FRED_CPIAUCSL", db_path=db_path)
    assert "FRED_CPIAUCSL" in summary
    assert "Consumer Price Index" in summary
    assert "missing_values" in summary

    with connection(db_path) as con:
        download_statuses = con.execute(
            "SELECT DISTINCT status FROM exo_download_log"
        ).fetchall()
        assert download_statuses == [("success",)]


def test_build_sample_database_requires_fixtures(tmp_path: Path):
    empty = tmp_path / "empty_fixtures"
    empty.mkdir()
    with pytest.raises(FileNotFoundError):
        build_sample_database(
            db_path=tmp_path / "missing.duckdb",
            fixtures_dir=empty,
            raw_root=tmp_path / "raw",
        )
