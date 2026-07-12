"""Source adapter contracts and shared ingest helpers."""

from __future__ import annotations

import json
import uuid
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from exo_registry.config import RAW_DIR


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def make_download_id() -> str:
    return uuid.uuid4().hex


def make_timestamp_dir_name(when: Optional[datetime] = None, suffix: str = "") -> str:
    moment = when or utc_now()
    base = moment.strftime("%Y%m%dT%H%M%S%fZ")
    return f"{base}_{suffix}" if suffix else base


@dataclass
class SeriesRef:
    """Minimal series identity needed by an adapter."""

    series_id: str
    source_id: str
    provider_series_id: str
    frequency: str = ""
    series_name: str = ""


@dataclass
class FetchResult:
    """Result of a single adapter fetch before persistence."""

    series: SeriesRef
    payload: Any
    api_call: str
    content_type: str = "application/json"
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class StoredFetch:
    """Persisted raw artifact with provenance fields."""

    download_id: str
    series_id: str
    source_id: str
    api_call: str
    raw_path: str
    downloaded_at: datetime
    status: str
    message: str = ""
    metadata_path: str = ""


class SourceAdapter(ABC):
    """Base contract for source-specific download adapters."""

    source_id: str

    @abstractmethod
    def fetch(self, series: SeriesRef) -> FetchResult:
        """Download provider data for one registered series."""


def write_raw_artifact(
    result: FetchResult,
    *,
    download_id: Optional[str] = None,
    downloaded_at: Optional[datetime] = None,
    raw_root: Optional[Path] = None,
) -> StoredFetch:
    """
    Persist a versioned raw download. Never overwrites prior downloads.

    Layout: data/raw/{source}/{series_id}/{timestamp}/response.* + meta.json
    """
    when = downloaded_at or utc_now()
    did = download_id or make_download_id()
    root = Path(raw_root) if raw_root is not None else RAW_DIR
    out_dir = (
        root
        / result.series.source_id.lower()
        / result.series.series_id
        / make_timestamp_dir_name(when, suffix=did[:8])
    )
    out_dir.mkdir(parents=True, exist_ok=False)

    if result.content_type == "application/json" or isinstance(result.payload, (dict, list)):
        response_path = out_dir / "response.json"
        with response_path.open("w", encoding="utf-8") as fh:
            json.dump(result.payload, fh, indent=2, default=str)
    else:
        response_path = out_dir / "response.bin"
        with response_path.open("wb") as fh:
            fh.write(result.payload if isinstance(result.payload, bytes) else str(result.payload).encode("utf-8"))

    meta = {
        "download_id": did,
        "series_id": result.series.series_id,
        "source_id": result.series.source_id,
        "provider_series_id": result.series.provider_series_id,
        "api_call": result.api_call,
        "downloaded_at": when.isoformat(),
        "content_type": result.content_type,
        "adapter_metadata": result.metadata,
        "series": asdict(result.series),
    }
    meta_path = out_dir / "meta.json"
    with meta_path.open("w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2)

    return StoredFetch(
        download_id=did,
        series_id=result.series.series_id,
        source_id=result.series.source_id,
        api_call=result.api_call,
        raw_path=str(response_path),
        downloaded_at=when.replace(tzinfo=None) if when.tzinfo else when,
        status="success",
        message="",
        metadata_path=str(meta_path),
    )
