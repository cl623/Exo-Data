"""Tests for raw artifact persistence."""

from pathlib import Path

from exo_registry.ingest.base import FetchResult, SeriesRef, write_raw_artifact


def test_write_raw_artifact_creates_versioned_files(tmp_path: Path):
    series = SeriesRef(
        series_id="FRED_UNRATE",
        source_id="FRED",
        provider_series_id="UNRATE",
    )
    result = FetchResult(
        series=series,
        payload={"observations": {"observations": []}},
        api_call="https://example.test",
    )
    stored = write_raw_artifact(result, raw_root=tmp_path)
    raw = Path(stored.raw_path)
    meta = Path(stored.metadata_path)
    assert raw.exists()
    assert meta.exists()
    assert "FRED_UNRATE" in str(raw)
    # Second write must not overwrite — new timestamp dir
    stored2 = write_raw_artifact(result, raw_root=tmp_path)
    assert stored2.raw_path != stored.raw_path
    assert Path(stored2.raw_path).exists()
