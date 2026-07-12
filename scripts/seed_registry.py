#!/usr/bin/env python
"""Seed source and series registries from CSV into DuckDB."""

from exo_registry.cli import main

if __name__ == "__main__":
    raise SystemExit(main(["seed"]))
