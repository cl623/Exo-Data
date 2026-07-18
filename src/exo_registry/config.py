"""Project paths and environment configuration."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]

load_dotenv(PROJECT_ROOT / ".env")

DATA_DIR = PROJECT_ROOT / "data"
REGISTRY_DIR = DATA_DIR / "registry"
FIXTURES_DIR = DATA_DIR / "fixtures"
RAW_DIR = Path(os.getenv("EXO_RAW_DIR", DATA_DIR / "raw"))
PROCESSED_DIR = DATA_DIR / "processed"
DB_DIR = PROJECT_ROOT / "db"
DB_PATH = Path(os.getenv("EXO_DB_PATH", DB_DIR / "exo_registry.duckdb"))
SAMPLE_DB_PATH = Path(os.getenv("EXO_SAMPLE_DB_PATH", DB_DIR / "exo_registry_sample.duckdb"))

SOURCE_REGISTRY_CSV = REGISTRY_DIR / "exo_source_registry.csv"
SERIES_REGISTRY_CSV = REGISTRY_DIR / "exo_series_registry.csv"

PROCESSING_VERSION = "0.1.0"

FRED_API_KEY = os.getenv("FRED_API_KEY", "")
FRED_API_BASE = "https://api.stlouisfed.org/fred"


def ensure_directories() -> None:
    """Create standard data and database directories if missing."""
    for path in (REGISTRY_DIR, RAW_DIR, PROCESSED_DIR, DB_DIR):
        path.mkdir(parents=True, exist_ok=True)
    for source in ("fred", "bls", "sec", "regdata", "fedreg"):
        (RAW_DIR / source).mkdir(parents=True, exist_ok=True)
