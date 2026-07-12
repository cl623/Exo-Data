"""Command-line interface for the exogenous data registry."""

from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from exo_registry.config import DB_PATH, ensure_directories
from exo_registry.db import init_database
from exo_registry.ingest import IngestError, ingest_series
from exo_registry.registry import RegistryValidationError, seed_registry
from exo_registry.summary import series_summary
from exo_registry.transform import CleanError, clean_series, run_quality_checks


def cmd_init_db(_: argparse.Namespace) -> int:
    ensure_directories()
    path = init_database()
    print(f"Initialized database schema at {path}")
    return 0


def cmd_seed(_: argparse.Namespace) -> int:
    ensure_directories()
    try:
        result = seed_registry()
    except RegistryValidationError as exc:
        print(f"Registry validation failed: {exc}", file=sys.stderr)
        return 1
    print(f"Seeded {result['sources']} sources and {result['series']} series into {DB_PATH}")
    return 0


def cmd_ingest(args: argparse.Namespace) -> int:
    try:
        stored = ingest_series(args.series_id)
    except IngestError as exc:
        print(f"Ingest failed: {exc}", file=sys.stderr)
        return 1
    print(
        f"Downloaded {stored.series_id} -> {stored.raw_path} "
        f"(download_id={stored.download_id}, status={stored.status})"
    )
    return 0


def cmd_clean(args: argparse.Namespace) -> int:
    try:
        result = clean_series(args.series_id, download_id=args.download_id)
    except CleanError as exc:
        print(f"Clean failed: {exc}", file=sys.stderr)
        return 1
    print(
        f"Cleaned {result['series_id']}: {result['rows']} rows "
        f"({result['missing_values']} missing) download_id={result['download_id']}"
    )
    return 0


def cmd_quality(args: argparse.Namespace) -> int:
    try:
        flags = run_quality_checks(args.series_id, download_id=args.download_id)
    except ValueError as exc:
        print(f"Quality checks failed: {exc}", file=sys.stderr)
        return 1
    if not flags:
        print(f"No quality flags for {args.series_id}")
        return 0
    print(f"Wrote {len(flags)} quality flag(s) for {args.series_id}:")
    for flag in flags:
        print(f"  [{flag['flag_level']}] {flag['check_type']}: {flag['description']}")
    return 0


def cmd_pipeline(args: argparse.Namespace) -> int:
    """Ingest -> clean -> quality for one series."""
    if cmd_ingest(args) != 0:
        return 1
    if cmd_clean(args) != 0:
        return 1
    return cmd_quality(args)


def cmd_summary(args: argparse.Namespace) -> int:
    print(series_summary(args.series_id))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="exo-registry",
        description="AI-assisted Exogenous Data Registry (MVP)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-db", help="Create DuckDB file and schema")
    p_init.set_defaults(func=cmd_init_db)

    p_seed = sub.add_parser("seed", help="Load source/series CSVs into DuckDB")
    p_seed.set_defaults(func=cmd_seed)

    p_ingest = sub.add_parser("ingest", help="Download one registered series (FRED MVP)")
    p_ingest.add_argument("series_id", help="Registry series_id, e.g. FRED_CPIAUCSL")
    p_ingest.set_defaults(func=cmd_ingest)

    p_clean = sub.add_parser("clean", help="Standardize latest raw download into observations")
    p_clean.add_argument("series_id")
    p_clean.add_argument("--download-id", default=None)
    p_clean.set_defaults(func=cmd_clean)

    p_quality = sub.add_parser("quality", help="Run mechanical quality checks")
    p_quality.add_argument("series_id")
    p_quality.add_argument("--download-id", default=None)
    p_quality.set_defaults(func=cmd_quality)

    p_pipe = sub.add_parser("pipeline", help="ingest + clean + quality for one series")
    p_pipe.add_argument("series_id")
    p_pipe.add_argument("--download-id", default=None)
    p_pipe.set_defaults(func=cmd_pipeline)

    p_sum = sub.add_parser("summary", help="Print Overview-style series summary")
    p_sum.add_argument("series_id")
    p_sum.set_defaults(func=cmd_summary)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
