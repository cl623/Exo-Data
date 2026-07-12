"""DuckDB connection helpers and schema management."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional, Union

import duckdb

from exo_registry.config import DB_PATH, ensure_directories

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS exo_source (
    source_id VARCHAR PRIMARY KEY,
    source_name VARCHAR NOT NULL,
    provider VARCHAR NOT NULL,
    domain VARCHAR,
    base_url VARCHAR,
    api_available VARCHAR,
    methodology_available VARCHAR,
    vintage_available VARCHAR,
    release_date_available VARCHAR,
    notes VARCHAR,
    last_checked_date DATE
);

CREATE TABLE IF NOT EXISTS exo_series (
    series_id VARCHAR PRIMARY KEY,
    source_id VARCHAR NOT NULL REFERENCES exo_source(source_id),
    provider_series_id VARCHAR NOT NULL,
    series_name VARCHAR NOT NULL,
    domain VARCHAR,
    frequency VARCHAR,
    unit VARCHAR,
    geography_level VARCHAR,
    industry_level VARCHAR,
    potential_use_case VARCHAR,
    methodology_doc_url VARCHAR,
    human_review_status VARCHAR,
    definition VARCHAR,
    start_date DATE,
    end_date DATE
);

CREATE TABLE IF NOT EXISTS exo_download_log (
    download_id VARCHAR PRIMARY KEY,
    series_id VARCHAR NOT NULL REFERENCES exo_series(series_id),
    source_id VARCHAR NOT NULL,
    api_call VARCHAR,
    raw_path VARCHAR NOT NULL,
    downloaded_at TIMESTAMP NOT NULL,
    status VARCHAR NOT NULL,
    message VARCHAR
);

CREATE TABLE IF NOT EXISTS exo_observation (
    series_id VARCHAR NOT NULL REFERENCES exo_series(series_id),
    obs_date DATE NOT NULL,
    value DOUBLE,
    source_id VARCHAR NOT NULL,
    download_id VARCHAR NOT NULL,
    download_ts TIMESTAMP NOT NULL,
    processing_version VARCHAR NOT NULL,
    PRIMARY KEY (series_id, obs_date, download_id)
);

CREATE TABLE IF NOT EXISTS exo_quality_flag (
    flag_id VARCHAR PRIMARY KEY,
    series_id VARCHAR NOT NULL REFERENCES exo_series(series_id),
    check_type VARCHAR NOT NULL,
    flag_level VARCHAR NOT NULL,
    description VARCHAR NOT NULL,
    detected_by VARCHAR NOT NULL,
    detected_at TIMESTAMP NOT NULL,
    download_id VARCHAR
);

CREATE TABLE IF NOT EXISTS exo_methodology_memo (
    memo_id VARCHAR PRIMARY KEY,
    series_id VARCHAR NOT NULL REFERENCES exo_series(series_id),
    series_name VARCHAR,
    provider VARCHAR,
    definition VARCHAR,
    collection_method VARCHAR,
    frequency VARCHAR,
    unit VARCHAR,
    seasonal_adjustment VARCHAR,
    release_schedule VARCHAR,
    revision_policy VARCHAR,
    coverage VARCHAR,
    known_limitations VARCHAR,
    mechanical_quality_flags VARCHAR,
    human_judgment_required VARCHAR,
    generated_at TIMESTAMP,
    generated_by VARCHAR
);

CREATE TABLE IF NOT EXISTS exo_human_review (
    review_id VARCHAR PRIMARY KEY,
    series_id VARCHAR NOT NULL REFERENCES exo_series(series_id),
    use_case_domain VARCHAR,
    use_case_name VARCHAR,
    decision_context VARCHAR,
    reviewer VARCHAR,
    relevance_judgment VARCHAR,
    reliability_judgment VARCHAR,
    timeliness_judgment VARCHAR,
    precision_judgment VARCHAR,
    approved_for_use VARCHAR,
    review_notes VARCHAR,
    review_date DATE
);
"""


def connect(db_path: Optional[Union[str, Path]] = None) -> duckdb.DuckDBPyConnection:
    """Open a DuckDB connection, creating parent directories as needed."""
    path = Path(db_path) if db_path is not None else DB_PATH
    ensure_directories()
    path.parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(path))


@contextmanager
def connection(db_path: Optional[Union[str, Path]] = None) -> Iterator[duckdb.DuckDBPyConnection]:
    """Context manager that closes the DuckDB connection on exit."""
    con = connect(db_path)
    try:
        yield con
    finally:
        con.close()


def init_schema(con: duckdb.DuckDBPyConnection) -> None:
    """Create all registry tables if they do not already exist."""
    con.execute(SCHEMA_SQL)


def init_database(db_path: Optional[Union[str, Path]] = None) -> Path:
    """Initialize the DuckDB file and schema; return the database path."""
    path = Path(db_path) if db_path is not None else DB_PATH
    with connection(path) as con:
        init_schema(con)
    return path
