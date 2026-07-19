# AGENTS.md

## Cursor Cloud specific instructions

This repository is a single Python CLI/library product, `exo-registry` (an "AI-Assisted Exogenous Data Registry"). There is no web server, Docker stack, or separate database daemon — DuckDB is embedded and writes to `db/exo_registry.duckdb`. Standard setup, commands, and layout are documented in `README.md`.

- Python is managed in a project virtualenv at `.venv/` (gitignored). The startup update script creates/refreshes it and installs the package editable with dev extras. Activate it with `source .venv/bin/activate`, or call tools directly via `.venv/bin/...` (e.g. `.venv/bin/pytest`, `.venv/bin/exo-registry`).
- There is no linter configured (no ruff/flake8/black); `pytest` is the automated check. Run it with `.venv/bin/pytest`. The suite uses fixtures and needs no network or API key.
- `exo-registry init-db` and `exo-registry seed` recreate/load the DuckDB registry from `data/registry/*.csv` and are safe to re-run. `summary <series_id>` works after seeding without any external calls.
- Live ingest is the only externally-dependent path: `exo-registry ingest`/`pipeline <series_id>` call the FRED API and require `FRED_API_KEY`. This key is provided as an environment secret in Cursor Cloud, so it is already exported as an env var — no `.env` is needed (locally, copy `.env.example` to `.env` instead). `config.py` uses `load_dotenv` without override, so the injected env var wins over `.env`. Without a key these commands fail fast with a clear message; everything else runs offline. Outbound HTTPS to `api.stlouisfed.org` is available in this environment.
