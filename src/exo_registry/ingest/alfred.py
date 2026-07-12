"""ALFRED vintage / as-of availability helpers (post-MVP placeholder).

Needed later to answer: which external values were available before an audit
or research decision date.
"""

from __future__ import annotations

from datetime import date
from typing import Optional


def fetch_vintage_as_of(series_id: str, as_of: date) -> Optional[str]:
    """Placeholder — ALFRED vintage support is planned for a later iteration."""
    raise NotImplementedError(
        "ALFRED vintage retrieval is planned for a later iteration. "
        f"Requested series_id={series_id}, as_of={as_of.isoformat()}"
    )
