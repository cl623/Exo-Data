"""Ingest package: adapters and orchestration."""

from exo_registry.ingest.base import (
    FetchResult,
    SeriesRef,
    SourceAdapter,
    StoredFetch,
    write_raw_artifact,
)
from exo_registry.ingest.pipeline import IngestError, adapter_for_source, ingest_series

__all__ = [
    "FetchResult",
    "IngestError",
    "SeriesRef",
    "SourceAdapter",
    "StoredFetch",
    "adapter_for_source",
    "ingest_series",
    "write_raw_artifact",
]
