"""SEC EDGAR adapter placeholder (post-MVP)."""

from exo_registry.ingest.base import FetchResult, SeriesRef, SourceAdapter


class SecAdapter(SourceAdapter):
    source_id = "SEC"

    def fetch(self, series: SeriesRef) -> FetchResult:
        raise NotImplementedError("SEC ingest adapter is planned for a later iteration.")
