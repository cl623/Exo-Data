"""Build a sample DuckDB database from committed FRED fixtures."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from exo_registry.config import (
    FIXTURES_DIR,
    RAW_DIR,
    SAMPLE_DB_PATH,
    ensure_directories,
)
from exo_registry.db import connection, init_database
from exo_registry.ingest.base import FetchResult, SeriesRef, SourceAdapter
from exo_registry.ingest.pipeline import ingest_series
from exo_registry.registry import seed_registry
from exo_registry.transform.clean import clean_series
from exo_registry.transform.quality import run_quality_checks


class FixtureAdapter(SourceAdapter):
    """Source adapter that returns a preloaded FRED-shaped payload."""

    source_id = "FRED"

    def __init__(self, payload: Dict[str, Any], *, fixture_path: Optional[Path] = None) -> None:
        self.payload = payload
        self.fixture_path = fixture_path

    def fetch(self, series: SeriesRef) -> FetchResult:
        if series.source_id != self.source_id:
            raise ValueError(
                f"FixtureAdapter cannot fetch series for source_id={series.source_id}"
            )
        label = self.fixture_path.name if self.fixture_path else series.series_id
        return FetchResult(
            series=series,
            payload=self.payload,
            api_call=f"fixture://fred/{label}",
            content_type="application/json",
            metadata={
                "fixture": True,
                "fixture_path": str(self.fixture_path) if self.fixture_path else "",
                "observation_count": len(
                    self.payload.get("observations", {}).get("observations", [])
                ),
            },
        )


def load_fixture_payload(path: Path) -> Dict[str, Any]:
    with path.open(encoding="utf-8") as fh:
        payload = json.load(fh)
    if not isinstance(payload, dict):
        raise ValueError(f"Fixture must be a JSON object: {path}")
    if "observations" not in payload:
        raise ValueError(f"Fixture missing observations block: {path}")
    return payload


def discover_fred_fixtures(fixtures_dir: Optional[Path] = None) -> List[Path]:
    """Return sorted FRED fixture paths named ``FRED_<id>.json``."""
    root = Path(fixtures_dir) if fixtures_dir is not None else FIXTURES_DIR / "fred"
    if not root.is_dir():
        return []
    return sorted(root.glob("FRED_*.json"))


def build_sample_database(
    *,
    db_path: Optional[Union[str, Path]] = None,
    fixtures_dir: Optional[Path] = None,
    raw_root: Optional[Path] = None,
    overwrite: bool = True,
) -> dict:
    """
    Initialize DuckDB, seed registries, and load fixture series through
    ingest → clean → quality without calling the live FRED API.
    """
    ensure_directories()
    target = Path(db_path) if db_path is not None else SAMPLE_DB_PATH
    fixture_root = Path(fixtures_dir) if fixtures_dir is not None else FIXTURES_DIR / "fred"
    artifact_root = Path(raw_root) if raw_root is not None else RAW_DIR / "sample"

    fixtures = discover_fred_fixtures(fixture_root)
    if not fixtures:
        raise FileNotFoundError(f"No FRED fixtures found under {fixture_root}")

    if overwrite and target.exists():
        target.unlink()
    if overwrite and artifact_root.exists():
        shutil.rmtree(artifact_root)

    init_database(target)
    seed = seed_registry(db_path=target)

    series_results: List[dict] = []
    for fixture_path in fixtures:
        series_id = fixture_path.stem
        payload = load_fixture_payload(fixture_path)
        adapter = FixtureAdapter(payload, fixture_path=fixture_path)
        stored = ingest_series(
            series_id,
            db_path=target,
            adapter=adapter,
            raw_root=artifact_root,
        )
        cleaned = clean_series(
            series_id,
            db_path=target,
            download_id=stored.download_id,
        )
        flags = run_quality_checks(
            series_id,
            db_path=target,
            download_id=stored.download_id,
        )
        series_results.append(
            {
                "series_id": series_id,
                "download_id": stored.download_id,
                "rows": cleaned["rows"],
                "missing_values": cleaned["missing_values"],
                "quality_flags": len(flags),
                "check_types": sorted({flag["check_type"] for flag in flags}),
                "fixture_path": str(fixture_path),
            }
        )

    with connection(target) as con:
        counts = {
            "sources": con.execute("SELECT COUNT(*) FROM exo_source").fetchone()[0],
            "series": con.execute("SELECT COUNT(*) FROM exo_series").fetchone()[0],
            "downloads": con.execute("SELECT COUNT(*) FROM exo_download_log").fetchone()[0],
            "observations": con.execute("SELECT COUNT(*) FROM exo_observation").fetchone()[0],
            "quality_flags": con.execute("SELECT COUNT(*) FROM exo_quality_flag").fetchone()[0],
        }

    return {
        "db_path": str(target),
        "raw_root": str(artifact_root),
        "seeded_sources": seed["sources"],
        "seeded_series": seed["series"],
        "fixture_series": series_results,
        "counts": counts,
    }
