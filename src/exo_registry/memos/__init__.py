"""AI methodology memo generation (post-MVP placeholder).

Future work: read methodology URLs and quality flags, then write a fixed-format
memo into exo_methodology_memo. The agent collects and structures evidence only;
it must not set approved_for_use or make audit judgments.
"""

from __future__ import annotations

MEMO_TEMPLATE = """Series name:
{series_name}

Provider:
{provider}

Definition:
{definition}

Collection method:
{collection_method}

Frequency:
{frequency}

Unit:
{unit}

Seasonal adjustment:
{seasonal_adjustment}

Release schedule:
{release_schedule}

Revision policy:
{revision_policy}

Coverage:
{coverage}

Known limitations:
{known_limitations}

Mechanical quality flags:
{mechanical_quality_flags}

Human judgment required:
{human_judgment_required}
"""


def generate_methodology_memo(series_id: str) -> str:
    """Placeholder — not implemented in MVP."""
    raise NotImplementedError(
        "Methodology memo generation is planned for a later iteration. "
        f"Requested series_id={series_id}"
    )
