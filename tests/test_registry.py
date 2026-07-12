"""Tests for registry CSV validation and seeding."""

from pathlib import Path

import pandas as pd
import pytest

from exo_registry.db import connection, init_database
from exo_registry.registry.loader import (
    RegistryValidationError,
    load_series_registry,
    load_source_registry,
    seed_registry,
    validate_registries,
)


def test_pilot_csvs_load_and_validate():
    sources = load_source_registry()
    series = load_series_registry()
    assert len(sources) == 5
    assert 10 <= len(series) <= 30
    assert validate_registries(sources, series) == []


def test_unknown_source_rejected():
    sources = load_source_registry()
    series = load_series_registry()
    series = series.copy()
    series.loc[0, "source_id"] = "NOT_A_SOURCE"
    errors = validate_registries(sources, series)
    assert errors


def test_seed_registry(tmp_path: Path):
    db_path = tmp_path / "test.duckdb"
    init_database(db_path)
    result = seed_registry(db_path=db_path)
    assert result["sources"] == 5
    assert result["series"] >= 10
    with connection(db_path) as con:
        n_sources = con.execute("SELECT COUNT(*) FROM exo_source").fetchone()[0]
        n_series = con.execute("SELECT COUNT(*) FROM exo_series").fetchone()[0]
    assert n_sources == result["sources"]
    assert n_series == result["series"]


def test_missing_column_raises(tmp_path: Path):
    bad = tmp_path / "bad_sources.csv"
    bad.write_text("source_id,source_name\nX,Y\n", encoding="utf-8")
    with pytest.raises(RegistryValidationError):
        load_source_registry(bad)
