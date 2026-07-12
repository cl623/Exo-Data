"""CSV registry load, validate, and seed helpers."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Sequence, Union

import pandas as pd

from exo_registry.config import SERIES_REGISTRY_CSV, SOURCE_REGISTRY_CSV
from exo_registry.db import connection, init_schema

SOURCE_COLUMNS: Sequence[str] = (
    "source_id",
    "source_name",
    "provider",
    "domain",
    "base_url",
    "api_available",
    "methodology_available",
    "vintage_available",
    "release_date_available",
    "notes",
)

SERIES_COLUMNS: Sequence[str] = (
    "series_id",
    "source_id",
    "provider_series_id",
    "series_name",
    "domain",
    "frequency",
    "unit",
    "geography_level",
    "industry_level",
    "potential_use_case",
    "methodology_doc_url",
    "human_review_status",
)


class RegistryValidationError(ValueError):
    """Raised when registry CSV files fail validation."""


def _require_columns(df: pd.DataFrame, required: Sequence[str], label: str) -> None:
    missing = [col for col in required if col not in df.columns]
    if missing:
        raise RegistryValidationError(f"{label} missing columns: {', '.join(missing)}")


def load_source_registry(path: Optional[Union[str, Path]] = None) -> pd.DataFrame:
    csv_path = Path(path) if path is not None else SOURCE_REGISTRY_CSV
    df = pd.read_csv(csv_path, dtype=str).fillna("")
    _require_columns(df, SOURCE_COLUMNS, "exo_source_registry")
    if df["source_id"].duplicated().any():
        dupes = df.loc[df["source_id"].duplicated(), "source_id"].tolist()
        raise RegistryValidationError(f"Duplicate source_id values: {dupes}")
    if (df["source_id"].str.strip() == "").any():
        raise RegistryValidationError("source_id must not be empty")
    return df[list(SOURCE_COLUMNS)].copy()


def load_series_registry(path: Optional[Union[str, Path]] = None) -> pd.DataFrame:
    csv_path = Path(path) if path is not None else SERIES_REGISTRY_CSV
    df = pd.read_csv(csv_path, dtype=str).fillna("")
    _require_columns(df, SERIES_COLUMNS, "exo_series_registry")
    if df["series_id"].duplicated().any():
        dupes = df.loc[df["series_id"].duplicated(), "series_id"].tolist()
        raise RegistryValidationError(f"Duplicate series_id values: {dupes}")
    if (df["series_id"].str.strip() == "").any():
        raise RegistryValidationError("series_id must not be empty")
    return df[list(SERIES_COLUMNS)].copy()


def validate_registries(
    source_df: pd.DataFrame,
    series_df: pd.DataFrame,
) -> List[str]:
    """Return a list of validation error messages (empty if valid)."""
    errors: List[str] = []
    known_sources = set(source_df["source_id"])
    unknown = sorted(set(series_df["source_id"]) - known_sources)
    if unknown:
        errors.append(f"series rows reference unknown source_id values: {unknown}")
    return errors


def seed_registry(
    db_path: Optional[Union[str, Path]] = None,
    source_csv: Optional[Union[str, Path]] = None,
    series_csv: Optional[Union[str, Path]] = None,
) -> dict:
    """Validate CSVs and replace exo_source / exo_series contents."""
    source_df = load_source_registry(source_csv)
    series_df = load_series_registry(series_csv)
    errors = validate_registries(source_df, series_df)
    if errors:
        raise RegistryValidationError("; ".join(errors))

    with connection(db_path) as con:
        init_schema(con)
        con.execute("DELETE FROM exo_quality_flag")
        con.execute("DELETE FROM exo_observation")
        con.execute("DELETE FROM exo_download_log")
        con.execute("DELETE FROM exo_methodology_memo")
        con.execute("DELETE FROM exo_human_review")
        con.execute("DELETE FROM exo_series")
        con.execute("DELETE FROM exo_source")
        con.register("source_df", source_df)
        con.execute(
            """
            INSERT INTO exo_source (
                source_id, source_name, provider, domain, base_url,
                api_available, methodology_available, vintage_available,
                release_date_available, notes
            )
            SELECT
                source_id, source_name, provider, domain, base_url,
                api_available, methodology_available, vintage_available,
                release_date_available, notes
            FROM source_df
            """
        )
        con.register("series_df", series_df)
        con.execute(
            """
            INSERT INTO exo_series (
                series_id, source_id, provider_series_id, series_name, domain,
                frequency, unit, geography_level, industry_level,
                potential_use_case, methodology_doc_url, human_review_status
            )
            SELECT
                series_id, source_id, provider_series_id, series_name, domain,
                frequency, unit, geography_level, industry_level,
                potential_use_case, methodology_doc_url, human_review_status
            FROM series_df
            """
        )

    return {
        "sources": int(len(source_df)),
        "series": int(len(series_df)),
    }
