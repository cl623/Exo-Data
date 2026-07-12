"""Ingest orchestration: registry lookup, adapter fetch, download log."""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Union

from exo_registry.db import connection, init_schema
from exo_registry.ingest.base import (
    SeriesRef,
    SourceAdapter,
    StoredFetch,
    make_download_id,
    utc_now,
    write_raw_artifact,
)
from exo_registry.ingest.fred import FredAdapter


class IngestError(RuntimeError):
    """Raised when ingest cannot proceed for a series."""


def get_series_ref(con, series_id: str) -> SeriesRef:
    row = con.execute(
        """
        SELECT series_id, source_id, provider_series_id, frequency, series_name
        FROM exo_series
        WHERE series_id = ?
        """,
        [series_id],
    ).fetchone()
    if row is None:
        raise IngestError(f"Series not found in registry: {series_id}")
    return SeriesRef(
        series_id=row[0],
        source_id=row[1],
        provider_series_id=row[2],
        frequency=row[3] or "",
        series_name=row[4] or "",
    )


def adapter_for_source(source_id: str) -> SourceAdapter:
    if source_id == "FRED":
        return FredAdapter()
    raise IngestError(
        f"No ingest adapter implemented for source_id={source_id}. "
        "MVP supports FRED only."
    )


def log_download(con, stored: StoredFetch) -> None:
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


def ingest_series(
    series_id: str,
    *,
    db_path: Optional[Union[str, Path]] = None,
    adapter: Optional[SourceAdapter] = None,
    raw_root: Optional[Path] = None,
) -> StoredFetch:
    """Fetch one registered series, write versioned raw files, log provenance."""
    with connection(db_path) as con:
        init_schema(con)
        series = get_series_ref(con, series_id)
        active_adapter = adapter or adapter_for_source(series.source_id)
        download_id = make_download_id()
        downloaded_at = utc_now()
        try:
            result = active_adapter.fetch(series)
            stored = write_raw_artifact(
                result,
                download_id=download_id,
                downloaded_at=downloaded_at,
                raw_root=raw_root,
            )
            log_download(con, stored)
            return stored
        except Exception as exc:
            failed = StoredFetch(
                download_id=download_id,
                series_id=series.series_id,
                source_id=series.source_id,
                api_call="",
                raw_path="",
                downloaded_at=downloaded_at.replace(tzinfo=None),
                status="failed",
                message=str(exc),
            )
            failed.raw_path = f"(failed:{download_id})"
            log_download(con, failed)
            raise IngestError(str(exc)) from exc
