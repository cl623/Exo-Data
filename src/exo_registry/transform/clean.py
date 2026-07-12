"""Clean and standardize raw downloads into exo_observation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional, Union

import pandas as pd

from exo_registry.config import PROCESSING_VERSION
from exo_registry.db import connection, init_schema
from exo_registry.ingest.fred import parse_fred_observations


class CleanError(RuntimeError):
    """Raised when raw data cannot be cleaned."""


def load_raw_payload(raw_path: str) -> Dict[str, Any]:
    path = Path(raw_path)
    if not path.exists():
        raise CleanError(f"Raw file not found: {raw_path}")
    if path.suffix.lower() != ".json":
        raise CleanError(f"Unsupported raw format for cleaning: {path.suffix}")
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def observations_from_fred_payload(payload: Dict[str, Any]) -> pd.DataFrame:
    rows = parse_fred_observations(payload)
    if not rows:
        return pd.DataFrame(columns=["obs_date", "value"])
    df = pd.DataFrame(rows)
    df["obs_date"] = pd.to_datetime(df["date"], errors="coerce").dt.strftime("%Y-%m-%d")
    # FRED uses "." for missing values
    df["value"] = pd.to_numeric(df["value"].replace(".", pd.NA), errors="coerce")
    return df[["obs_date", "value"]].copy()


def observations_from_payload(source_id: str, payload: Dict[str, Any]) -> pd.DataFrame:
    if source_id == "FRED":
        return observations_from_fred_payload(payload)
    raise CleanError(f"No cleaner implemented for source_id={source_id}")


def latest_successful_download(con, series_id: str) -> Optional[tuple]:
    return con.execute(
        """
        SELECT download_id, source_id, raw_path, downloaded_at
        FROM exo_download_log
        WHERE series_id = ? AND status = 'success'
        ORDER BY downloaded_at DESC
        LIMIT 1
        """,
        [series_id],
    ).fetchone()


def clean_series(
    series_id: str,
    *,
    db_path: Optional[Union[str, Path]] = None,
    download_id: Optional[str] = None,
    processing_version: str = PROCESSING_VERSION,
) -> dict:
    """
    Load the latest (or specified) successful raw download, standardize, and
    insert into exo_observation.
    """
    with connection(db_path) as con:
        init_schema(con)
        if download_id:
            row = con.execute(
                """
                SELECT download_id, source_id, raw_path, downloaded_at
                FROM exo_download_log
                WHERE series_id = ? AND download_id = ? AND status = 'success'
                """,
                [series_id, download_id],
            ).fetchone()
        else:
            row = latest_successful_download(con, series_id)

        if row is None:
            raise CleanError(f"No successful download found for series_id={series_id}")

        did, source_id, raw_path, downloaded_at = row
        payload = load_raw_payload(raw_path)
        obs = observations_from_payload(source_id, payload)
        if obs.empty:
            raise CleanError(f"No observations parsed for series_id={series_id}")

        obs = obs.dropna(subset=["obs_date"])
        obs["series_id"] = series_id
        obs["source_id"] = source_id
        obs["download_id"] = did
        obs["download_ts"] = pd.Timestamp(downloaded_at)
        obs["processing_version"] = processing_version

        con.execute(
            "DELETE FROM exo_observation WHERE series_id = ? AND download_id = ?",
            [series_id, did],
        )
        con.register("obs_df", obs)
        con.execute(
            """
            INSERT INTO exo_observation (
                series_id, obs_date, value, source_id,
                download_id, download_ts, processing_version
            )
            SELECT
                series_id,
                CAST(obs_date AS DATE),
                value,
                source_id,
                download_id,
                CAST(download_ts AS TIMESTAMP),
                processing_version
            FROM obs_df
            """
        )

        missing_count = int(obs["value"].isna().sum())
        return {
            "series_id": series_id,
            "download_id": did,
            "rows": int(len(obs)),
            "missing_values": missing_count,
            "processing_version": processing_version,
        }
