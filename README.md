# AI-Assisted Exogenous Data Registry

Structured registry for public external data used in accounting, auditing, and risk analytics. The system catalogs sources and series, preserves versioned raw downloads, standardizes observations, and records mechanical quality flags. AI and human-review layers are scaffolded for later iterations; the MVP does not replace professional judgment.

## MVP scope

- Pilot registries: 5 sources, 18 series (CSV → DuckDB)
- End-to-end pipeline for **FRED** only: ingest → clean → quality → summary
- Placeholder adapters/modules for BLS, SEC, RegData, Federal Register, memos, review, and search

## Setup

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
# source .venv/bin/activate

pip install -e ".[dev]"
# or: pip install -r requirements.txt && pip install -e .

copy .env.example .env
# Add FRED_API_KEY from https://fred.stlouisfed.org/docs/api/api_key.html
```

## Quick start

```bash
exo-registry init-db
exo-registry seed
exo-registry pipeline FRED_CPIAUCSL
exo-registry summary FRED_CPIAUCSL
```

### Offline sample database (no API key)

Committed FRED-shaped fixtures under `data/fixtures/fred/` build a full sample DuckDB so ingest → clean → quality → summary can be verified without network access:

```bash
exo-registry build-sample
EXO_DB_PATH=db/exo_registry_sample.duckdb exo-registry summary FRED_CPIAUCSL
```

Equivalent script: `python scripts/build_sample_db.py`.

Override the output path with `--db-path` or `EXO_SAMPLE_DB_PATH`.

Equivalent without the console script:

```bash
python -m exo_registry.cli init-db
python -m exo_registry.cli seed
python scripts/init_db.py
python scripts/seed_registry.py
```

## CLI commands

| Command | Purpose |
|---------|---------|
| `init-db` | Create DuckDB schema |
| `seed` | Load `data/registry/*.csv` into DuckDB |
| `ingest <series_id>` | Download versioned raw data (FRED) |
| `clean <series_id>` | Write standardized `exo_observation` rows |
| `quality <series_id>` | Run mechanical quality checks |
| `pipeline <series_id>` | ingest + clean + quality |
| `summary <series_id>` | Print Overview-style series record |
| `build-sample` | Build offline sample DuckDB from `data/fixtures` |

## Layout

```text
data/registry/     Pilot source and series CSVs
data/fixtures/     Offline FRED sample payloads for build-sample
data/raw/          Immutable versioned downloads
db/                DuckDB database file
src/exo_registry/  Package modules (registry, ingest, transform, …)
tests/             Unit tests (no live API required)
```

## Design rules

- Ingest only series present in the registry
- Never overwrite raw downloads
- Quality flags are not audit conclusions
- AI memos (future) collect evidence; humans decide fitness for use

## Tests

```bash
pytest
```
