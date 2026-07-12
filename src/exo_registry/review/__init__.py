"""Human review layer (post-MVP placeholder).

Future work: capture relevance / reliability / timeliness / precision judgments
and approved_for_use decisions in exo_human_review. Quality flags and AI memos
never set approved_for_use.
"""

from __future__ import annotations

from typing import Optional


def record_human_review(
    series_id: str,
    *,
    reviewer: str,
    use_case_name: str,
    approved_for_use: Optional[str] = None,
    review_notes: str = "",
) -> str:
    """Placeholder — not implemented in MVP."""
    raise NotImplementedError(
        "Human review recording is planned for a later iteration. "
        f"Requested series_id={series_id}, reviewer={reviewer}, "
        f"use_case={use_case_name}, approved={approved_for_use}, notes={review_notes!r}"
    )
