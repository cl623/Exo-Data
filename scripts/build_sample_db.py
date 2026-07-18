#!/usr/bin/env python
"""Build an offline sample DuckDB database from committed FRED fixtures."""

from exo_registry.cli import main

if __name__ == "__main__":
    raise SystemExit(main(["build-sample"]))
