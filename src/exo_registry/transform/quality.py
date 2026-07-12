"""Mechanical data quality checks — flags only, no audit judgments."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional, Union

import pandas as pd

from exo_registry.db import connection, init_schema

JUMP_PCT_THRESHOLD = 0.25
STALE_PERIODS = 3


def _flag_id() -> str:
    return uuid.uuid4().hex


def _utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _expected_freq_delta(frequency: str) -> Optional[pd.DateOffset]:
    freq = (frequency or "").strip().lower()
    if freq == "monthly":
        return pd.DateOffset(months=1)
    if freq == "quarterly":
        return pd.DateOffset(months=3)
    if freq == "annual" or freq == "yearly":
        return pd.DateOffset(years=1)
    if freq == "daily":
        return pd.DateOffset(days=1)
    return None


def check_missing_values(series_id: str, df: pd.DataFrame) -> List[dict]:
    missing = int(df["value"].isna().sum())
    if missing == 0:
        return []
    return [
        {
            "series_id": series_id,
            "check_type": "missing_values",
            "flag_level": "warning",
            "description": f"{missing} missing observation(s) were detected.",
            "detected_by": "programmatic check",
        }
    ]


def check_duplicate_dates(series_id: str, df: pd.DataFrame) -> List[dict]:
    dupes = int(df["obs_date"].duplicated().sum())
    if dupes == 0:
        return []
    return [
        {
            "series_id": series_id,
            "check_type": "duplicate_dates",
            "flag_level": "warning",
            "description": f"{dupes} duplicated observation date(s) were detected.",
            "detected_by": "programmatic check",
        }
    ]


def check_frequency_gaps(series_id: str, df: pd.DataFrame, frequency: str) -> List[dict]:
    delta = _expected_freq_delta(frequency)
    if delta is None or df.empty:
        return []

    dates = pd.to_datetime(df["obs_date"]).sort_values().drop_duplicates()
    if len(dates) < 2:
        return []

    gaps = 0
    for prev, curr in zip(dates[:-1], dates[1:]):
        expected = prev + delta
        if curr > expected + pd.Timedelta(days=10):
            gaps += 1

    if gaps == 0:
        return []
    return [
        {
            "series_id": series_id,
            "check_type": "frequency_gaps",
            "flag_level": "warning",
            "description": (
                f"{gaps} unexpected gap(s) detected relative to {frequency} frequency."
            ),
            "detected_by": "programmatic check",
        }
    ]


def check_abnormal_jumps(
    series_id: str,
    df: pd.DataFrame,
    threshold: float = JUMP_PCT_THRESHOLD,
) -> List[dict]:
    work = df.dropna(subset=["value"]).sort_values("obs_date")
    if len(work) < 2:
        return []

    values = work["value"].astype(float)
    pct = values.pct_change().abs()
    jump_count = int((pct > threshold).sum())
    if jump_count == 0:
        return []
    return [
        {
            "series_id": series_id,
            "check_type": "abnormal_jumps",
            "flag_level": "info",
            "description": (
                f"{jump_count} adjacent change(s) exceeded "
                f"{threshold:.0%} absolute percent change."
            ),
            "detected_by": "programmatic check",
        }
    ]


def check_stale_series(series_id: str, df: pd.DataFrame, frequency: str) -> List[dict]:
    delta = _expected_freq_delta(frequency)
    if delta is None or df.empty:
        return []

    last = pd.to_datetime(df["obs_date"]).max()
    now = pd.Timestamp.utcnow().tz_localize(None)
    cutoff = now
    for _ in range(STALE_PERIODS + 1):
        cutoff = cutoff - delta

    if last >= cutoff:
        return []
    return [
        {
            "series_id": series_id,
            "check_type": "stale_or_discontinued",
            "flag_level": "warning",
            "description": (
                f"Latest observation is {last.date()}; series may be stale "
                f"or discontinued for {frequency} frequency."
            ),
            "detected_by": "programmatic check",
        }
    ]


def run_quality_checks(
    series_id: str,
    *,
    db_path: Optional[Union[str, Path]] = None,
    download_id: Optional[str] = None,
) -> List[dict]:
    """
    Run mechanical quality checks for one series and store flags.
    Replaces prior flags for the same series + download_id.
    """
    with connection(db_path) as con:
        init_schema(con)
        meta = con.execute(
            """
            SELECT frequency FROM exo_series WHERE series_id = ?
            """,
            [series_id],
        ).fetchone()
        if meta is None:
            raise ValueError(f"Series not found: {series_id}")
        frequency = meta[0] or ""

        if download_id is None:
            latest = con.execute(
                """
                SELECT download_id
                FROM exo_observation
                WHERE series_id = ?
                ORDER BY download_ts DESC
                LIMIT 1
                """,
                [series_id],
            ).fetchone()
            if latest is None:
                raise ValueError(f"No observations found for series_id={series_id}")
            download_id = latest[0]

        obs = con.execute(
            """
            SELECT obs_date, value
            FROM exo_observation
            WHERE series_id = ? AND download_id = ?
            ORDER BY obs_date
            """,
            [series_id, download_id],
        ).fetchdf()

        if obs.empty:
            raise ValueError(
                f"No observations for series_id={series_id} download_id={download_id}"
            )

        flags: List[dict] = []
        flags.extend(check_missing_values(series_id, obs))
        flags.extend(check_duplicate_dates(series_id, obs))
        flags.extend(check_frequency_gaps(series_id, obs, frequency))
        flags.extend(check_abnormal_jumps(series_id, obs))
        flags.extend(check_stale_series(series_id, obs, frequency))

        con.execute(
            "DELETE FROM exo_quality_flag WHERE series_id = ? AND download_id = ?",
            [series_id, download_id],
        )

        detected_at = _utcnow_naive()
        for flag in flags:
            con.execute(
                """
                INSERT INTO exo_quality_flag (
                    flag_id, series_id, check_type, flag_level,
                    description, detected_by, detected_at, download_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    _flag_id(),
                    flag["series_id"],
                    flag["check_type"],
                    flag["flag_level"],
                    flag["description"],
                    flag["detected_by"],
                    detected_at,
                    download_id,
                ],
            )

        return flags
