"""BLS adapter placeholder (post-MVP)."""

from exo_registry.ingest.base import FetchResult, SeriesRef, SourceAdapter


class BlsAdapter(SourceAdapter):
    source_id = "BLS"

    def fetch(self, series: SeriesRef) -> FetchResult:
        raise NotImplementedError("BLS ingest adapter is planned for a later iteration.")
