"""Search helper views (post-MVP placeholder).

Future work: SQL views / CLI filters by domain, use case, vintage, and flags.
"""

from __future__ import annotations

from typing import List, Optional


def search_series(
    *,
    domain: Optional[str] = None,
    use_case: Optional[str] = None,
    has_quality_flags: Optional[bool] = None,
) -> List[str]:
    """Placeholder — not implemented in MVP."""
    raise NotImplementedError(
        "Series search helpers are planned for a later iteration. "
        f"filters: domain={domain}, use_case={use_case}, flags={has_quality_flags}"
    )
