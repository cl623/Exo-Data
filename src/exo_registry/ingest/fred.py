"""FRED API source adapter."""

from __future__ import annotations

from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

from exo_registry.config import FRED_API_BASE, FRED_API_KEY
from exo_registry.ingest.base import FetchResult, SeriesRef, SourceAdapter


class FredAdapterError(RuntimeError):
    """Raised when a FRED API request fails."""


class FredAdapter(SourceAdapter):
    source_id = "FRED"

    def __init__(
        self,
        api_key: Optional[str] = None,
        session: Optional[requests.Session] = None,
        timeout: int = 60,
    ) -> None:
        self.api_key = api_key if api_key is not None else FRED_API_KEY
        self.session = session or requests.Session()
        self.timeout = timeout

    def fetch(self, series: SeriesRef) -> FetchResult:
        if series.source_id != self.source_id:
            raise FredAdapterError(
                f"FredAdapter cannot fetch series for source_id={series.source_id}"
            )
        if not self.api_key:
            raise FredAdapterError(
                "FRED_API_KEY is not set. Copy .env.example to .env and add a key."
            )

        params = {
            "series_id": series.provider_series_id,
            "api_key": self.api_key,
            "file_type": "json",
        }
        observations_url = f"{FRED_API_BASE}/series/observations?{urlencode(params)}"
        info_url = f"{FRED_API_BASE}/series?{urlencode(params)}"

        observations = self._get_json(observations_url)
        series_info = self._get_json(info_url)

        payload: Dict[str, Any] = {
            "series": series_info,
            "observations": observations,
        }
        redacted = {
            "series_id": series.provider_series_id,
            "file_type": "json",
            "api_key": "REDACTED",
        }
        api_call = f"{FRED_API_BASE}/series/observations?{urlencode(redacted)}"

        return FetchResult(
            series=series,
            payload=payload,
            api_call=api_call,
            content_type="application/json",
            metadata={
                "series_info_url": info_url.replace(self.api_key, "REDACTED"),
                "observation_count": len(observations.get("observations", [])),
            },
        )

    def _get_json(self, url: str) -> Dict[str, Any]:
        response = self.session.get(url, timeout=self.timeout)
        if response.status_code != 200:
            raise FredAdapterError(
                f"FRED request failed ({response.status_code}): {response.text[:500]}"
            )
        return response.json()


def parse_fred_observations(payload: Dict[str, Any]) -> list:
    """Extract observation dicts from a stored FRED raw payload."""
    observations = payload.get("observations", {})
    if isinstance(observations, dict):
        return list(observations.get("observations", []))
    return []
