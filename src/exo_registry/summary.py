"""Series summary formatting for CLI inspection."""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Union

from exo_registry.db import connection, init_schema


def series_summary(
    series_id: str,
    *,
    db_path: Optional[Union[str, Path]] = None,
) -> str:
    """Return a plain-text summary for one series (Overview §7 style)."""
    with connection(db_path) as con:
        init_schema(con)
        row = con.execute(
            """
            SELECT
                s.series_id,
                s.series_name,
                s.source_id,
                src.source_name,
                s.domain,
                s.frequency,
                s.unit,
                s.potential_use_case,
                s.methodology_doc_url,
                s.human_review_status
            FROM exo_series s
            JOIN exo_source src ON src.source_id = s.source_id
            WHERE s.series_id = ?
            """,
            [series_id],
        ).fetchone()
        if row is None:
            return f"Series not found: {series_id}"

        (
            sid,
            name,
            source_id,
            source_name,
            domain,
            frequency,
            unit,
            use_case,
            method_url,
            review_status,
        ) = row

        obs_stats = con.execute(
            """
            SELECT COUNT(*), MIN(obs_date), MAX(obs_date)
            FROM exo_observation
            WHERE series_id = ?
            """,
            [series_id],
        ).fetchone()
        obs_count, min_date, max_date = obs_stats

        flags = con.execute(
            """
            SELECT check_type, flag_level, description
            FROM exo_quality_flag
            WHERE series_id = ?
            ORDER BY detected_at DESC, check_type
            """,
            [series_id],
        ).fetchall()

        if flags:
            flag_lines = "\n".join(
                f"  - [{level}] {ctype}: {desc}" for ctype, level, desc in flags
            )
        else:
            flag_lines = "  No mechanical quality flags recorded."

        return f"""Series ID:
{sid}

Series name:
{name}

Source:
{source_name} ({source_id})

Domain:
{domain or "n/a"}

Frequency:
{frequency or "n/a"}

Unit:
{unit or "n/a"}

Observations loaded:
{obs_count} (from {min_date} to {max_date})

Methodology:
{method_url or "Not linked"}

Data Quality Flags:
{flag_lines}

Potential Use Cases:
{use_case or "n/a"}

Human Review Status:
{review_status or "Pending"}

Human Judgment Required:
A human reviewer should determine whether this series is sufficiently relevant,
reliable, timely, and precise for the intended research or audit use case.
"""
