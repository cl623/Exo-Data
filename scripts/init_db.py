#!/usr/bin/env python
"""Initialize the DuckDB schema."""

from exo_registry.cli import main

if __name__ == "__main__":
    raise SystemExit(main(["init-db"]))
