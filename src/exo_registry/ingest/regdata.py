"""RegData adapter placeholder (post-MVP)."""

from exo_registry.ingest.base import FetchResult, SeriesRef, SourceAdapter


class RegDataAdapter(SourceAdapter):
    source_id = "REGDATA"

    def fetch(self, series: SeriesRef) -> FetchResult:
        raise NotImplementedError("RegData ingest adapter is planned for a later iteration.")
