"""Federal Register adapter placeholder (post-MVP)."""

from exo_registry.ingest.base import FetchResult, SeriesRef, SourceAdapter


class FedRegAdapter(SourceAdapter):
    source_id = "FEDREG"

    def fetch(self, series: SeriesRef) -> FetchResult:
        raise NotImplementedError(
            "Federal Register ingest adapter is planned for a later iteration."
        )
